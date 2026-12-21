-- Return only discrepancies and unresolved events.
with totals as (
 select campaign,room,sum(direct+matched) as raised,sum(matched) as used
 from postings join intents on intents.id=postings.intent group by campaign,room
)
select 'campaign' as issue,id from campaigns c left join totals t on t.campaign=c.id where c.raised<>coalesce(t.raised,0)
union all select 'budget',room from funds f where budget-available<>coalesce((select sum(used) from totals t where t.room=f.room),0)
union all select 'ledger',intent from ledger group by intent having sum(sen)<>0
union all select 'confirmation',i.id from intents i left join events e on e.intent=i.id left join postings p on p.intent=i.id
 where (i.status='confirmed')<>(p.intent is not null) or (i.status='pending')<>(e.intent is null) or p.direct<>i.amount
union all select 'manual review',id from intents where status='review'
union all select 'payload conflict',intent from conflicts;
