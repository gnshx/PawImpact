create table if not exists simulated_returns(
 intent uuid primary key references events, reason text not null, recorded timestamptz not null default now()
);
create table if not exists activity_log(
 intent uuid references intents, outcome text not null, occurred timestamptz not null,
 primary key(intent,outcome)
);
create table if not exists daily_checks(
 day date primary key, checked timestamptz not null default now(), events bigint not null,
 postings bigint not null, net bigint not null, committed bigint not null, flags bigint not null
);
create or replace view open_issues as
 select d.* from discrepancies d where issue<>'manual review'
 or not exists(select from simulated_returns r where r.intent=d.id);
do $$
declare rel text;
begin
 foreach rel in array array['simulated_returns','activity_log','daily_checks','outbox'] loop
 execute format('create or replace trigger immutable before update or delete on %I for each row execute function deny_change()',rel);
 end loop;
end $$;
