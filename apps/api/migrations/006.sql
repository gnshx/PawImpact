create table if not exists refunds(
 intent uuid primary key references postings, created timestamptz not null default now()
);
create or replace trigger immutable before update or delete on refunds for each row execute function deny_change();
alter table intents drop constraint if exists intents_status_check;
alter table intents add constraint intents_status_check check(status in ('pending','confirmed','review','failed','refunded'));
create or replace view journal as
 select l.*, 'settlement' as kind from ledger l
 union all
 select l.intent,l.campaign,l.room,l.account,-l.sen,'refund' from ledger l join refunds using(intent);
create or replace view discrepancies as
 select c.room,'campaign' issue,c.id from campaigns c
 where c.raised<>coalesce((select sum(sen) from journal j where j.campaign=c.id and account='restricted'),0)
 union all select f.room,'budget',f.room from funds f
 where f.budget-f.available<>coalesce((select -sum(sen) from journal j where j.room=f.room and account='sponsor'),0)
 union all select room,'ledger',intent from journal group by room,intent,kind having sum(sen)<>0
 union all select i.room,'confirmation',i.id from intents i left join events e on e.intent=i.id
 left join postings p on p.intent=i.id left join refunds r on r.intent=i.id
 where (i.status in ('confirmed','refunded'))<>(p.intent is not null)
 or (i.status='pending')<>(e.intent is null) or p.direct<>i.amount
 or (i.status='refunded')<>(r.intent is not null)
 or (i.status in ('confirmed','refunded') and e.payload_hash<>encode(sha256(convert_to(i.id::text||':MYR:'||i.amount::text,'UTF8')),'hex'))
 union all select room,'manual review',id from intents where status='review'
 union all select room,'payload conflict',intent from conflicts join intents on intent=id;
