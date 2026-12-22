alter table campaigns
 add column if not exists beneficiary text not null default 'Demo shelter',
 add column if not exists category text not null default 'General',
 add column if not exists story text not null default '',
 add column if not exists milestones jsonb not null default '[]',
 add column if not exists days int not null default 30 check(days between 1 and 90),
 add column if not exists parent_id uuid references campaigns(id),
 add column if not exists created timestamptz not null default now();
create unique index if not exists one_revision on campaigns(parent_id) where parent_id is not null;
alter table funds
 add column if not exists ratio integer not null default 10000 check(ratio between 1 and 10000),
 add column if not exists campaign_cap bigint check(campaign_cap>0),
 add column if not exists category text not null default 'All';
create table if not exists shares(
 id uuid primary key default gen_random_uuid(), campaign uuid not null references campaigns,
 created timestamptz not null default now(), revoked timestamptz
);
create unique index if not exists active_share on shares(campaign) where revoked is null;
create table if not exists supporters(
 id uuid primary key default gen_random_uuid(), token text unique not null,
 share uuid references shares not null, expires timestamptz not null
);
alter table intents add column if not exists supporter uuid references supporters;
alter table intents drop constraint if exists intents_room_request_key_key;
create unique index if not exists intent_key on intents(room,supporter,request_key) nulls not distinct;
create index if not exists intents_campaign on intents(campaign);
create or replace view published_cases as
 select id,room,animal,species,purpose,beneficiary,category,story,milestones,goal,raised,reviewed,
 reviewed+days*interval '1 day' as deadline,
 (select updates from timeline where campaign=c.id) updates,
 extract(day from now()-reviewed)::int age_days,
 case when exists(select from paused where campaign=c.id) then 'paused'
 when raised=goal then 'funded'
 when reviewed+days*interval '1 day'<=now() then 'ended' else 'published' end status
 from campaigns c where c.status='published';
