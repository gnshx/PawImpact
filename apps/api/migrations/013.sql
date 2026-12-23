-- One workspace donor per room. Link guests use tab-local following only.
create table if not exists follows(
 campaign uuid primary key references campaigns on delete cascade,
 seen timestamptz not null default now()
);
