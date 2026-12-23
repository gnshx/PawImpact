create table if not exists limits(
 bucket timestamptz not null, subject text not null, hits int not null,
 primary key(bucket,subject)
);
-- Only the disposable hosted schema uses this retention job. Preserve the
-- accounting history for a full day after the last role expires.
create or replace function pawimpact_web.purge_demo() returns int
language plpgsql security definer set search_path=pg_catalog,pawimpact_web,pg_temp as $$
declare rooms uuid[]; tbl text;
begin
 delete from ceremonies where expires<now();
 delete from limits where bucket < now()-interval '2 hours';
 delete from evidence_objects where expires<now();
 select array_agg(room) into rooms from
 (select room from actors group by room having max(expires)<now()-interval '1 day' limit 200) expired;
 if rooms is null then return 0; end if;
 -- Hold exclusive table locks through commit. The app role cannot change triggers.
 foreach tbl in array array['actions','postings','events','refunds','notices','resolutions','simulated_returns','activity_log','daily_checks','outbox','campaigns'] loop
   execute format('alter table pawimpact_web.%I disable trigger user',tbl);
 end loop;
 delete from resolutions where notice in (select n.id from notices n join campaigns c on c.id=n.campaign where c.room=any(rooms));
 delete from notices where campaign in(select id from campaigns where room=any(rooms));
 delete from actions where campaign in(select id from campaigns where room=any(rooms));
 foreach tbl in array array['activity_log','simulated_returns','outbox','conflicts','refunds','postings','events'] loop
   execute format('delete from pawimpact_web.%I where intent in(select id from pawimpact_web.intents where room=any($1))',tbl) using rooms;
 end loop;
 delete from intents where room=any(rooms);
 delete from supporters where share in(select s.id from shares s join campaigns c on s.campaign=c.id where c.room=any(rooms));
 delete from shares where campaign in(select id from campaigns where room=any(rooms));
 delete from campaigns where room=any(rooms);
 delete from funds where room=any(rooms);
 delete from actors where room=any(rooms);
 foreach tbl in array array['actions','postings','events','refunds','notices','resolutions','simulated_returns','activity_log','daily_checks','outbox','campaigns'] loop
   execute format('alter table pawimpact_web.%I enable trigger user',tbl);
 end loop;
 return cardinality(rooms);
end $$;
revoke all on function pawimpact_web.purge_demo() from public;
grant usage on schema pawimpact_web to pawimpact_runtime;
grant select on all tables in schema pawimpact_web to pawimpact_runtime;
grant insert on actors,campaigns,actions,funds,intents,events,conflicts,postings,outbox,evidence_objects,refunds,notices,resolutions,shares,supporters,pictures,simulated_returns,activity_log,daily_checks,limits to pawimpact_runtime;
grant update on actors,campaigns,funds,intents,shares,pictures,limits to pawimpact_runtime;
grant delete on campaigns,evidence_objects to pawimpact_runtime;
grant execute on function pawimpact_web.purge_demo() to pawimpact_runtime;
grant insert,delete on ceremonies to pawimpact_runtime;
grant update(invite,credential,public_key,counter) on memberships to pawimpact_runtime;
grant insert,update,delete on follows to pawimpact_runtime;
