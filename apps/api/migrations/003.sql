-- Review freezes the submitted fields. Settlement may still advance raised.
create or replace function protect_snapshot() returns trigger language plpgsql as $$
begin
 if old.status='draft' then
   if tg_op='DELETE' then return old; end if;
   if new.status not in ('draft','submitted') then raise exception 'review required'; end if;
   return new;
 end if;
 if tg_op='DELETE' or
    (old.status='submitted' and (new.status not in ('published','rejected') or new.reviewed is null or new.reason is null
       or (to_jsonb(new)-array['status','reason','reviewed']) is distinct from (to_jsonb(old)-array['status','reason','reviewed'])))
    or (old.status in ('published','rejected') and (to_jsonb(new)-'raised') is distinct from (to_jsonb(old)-'raised'))
 then raise exception 'immutable snapshot'; end if;
 return new;
end $$;
create or replace trigger protect_snapshot before update or delete on campaigns
 for each row execute function protect_snapshot();
