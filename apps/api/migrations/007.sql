create table if not exists notices(
 id uuid primary key default gen_random_uuid(), campaign uuid not null references campaigns,
 kind text not null check(kind in ('update','report')), body text not null,
 created timestamptz not null default now()
);
create table if not exists resolutions(
 notice uuid primary key references notices,
 decision text not null check(decision in ('publish','dismiss','pause','resume')),
 reason text not null, decided timestamptz not null default clock_timestamp()
);
create or replace trigger immutable before update or delete on notices for each row execute function deny_change();
create or replace trigger immutable before update or delete on resolutions for each row execute function deny_change();
create index if not exists notice_campaign on notices(campaign);
create or replace view paused as
 select campaign from (
 select distinct on (campaign) campaign, decision from resolutions join notices on notice=id
 where decision in ('pause','resume') order by campaign,decided desc,notice
 ) last_action where decision='pause';
create or replace view timeline as
 select campaign,json_agg(json_build_object('text',body,'date',decided) order by decided desc) updates
 from notices join resolutions on notice=id where kind='update' and decision='publish' group by campaign;
