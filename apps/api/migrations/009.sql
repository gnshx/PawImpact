create table if not exists pictures(
 campaign uuid primary key references campaigns on delete cascade,
 alt text not null check(length(alt) between 3 and 160),
 data bytea not null check(octet_length(data) between 1 and 2097152),
 consented_at timestamptz not null default now()
);
