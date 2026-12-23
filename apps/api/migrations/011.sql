alter table intents add column if not exists stripe_test boolean not null default false;
alter table intents add column if not exists checkout_session text unique;
