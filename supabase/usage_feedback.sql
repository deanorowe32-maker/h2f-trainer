-- Applied to project ensaxbeodtpdlcqplzhy as migration usage_counts_and_feedback (2026-12-08).
-- Anonymous usage counts: one row per day per key (open, tab:x, feat:x). No device id, name or data.
create table if not exists public.usage_daily(day date not null, k text not null, n int not null default 0, primary key(day, k));
alter table public.usage_daily enable row level security;
-- Feedback sent from the app's Feedback sheet.
create table if not exists public.feedback(
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  kind text not null check (kind in ('bug','idea','other')),
  msg text not null check (char_length(msg) between 3 and 1000),
  screen text check (screen is null or char_length(screen) <= 20),
  ver text check (ver is null or char_length(ver) <= 40),
  contact text check (contact is null or char_length(contact) <= 120)
);
alter table public.feedback enable row level security;
-- Fixed 2026-12-12 (migration usage_hit_fix_ambiguous_k): the loop variable used to be called k, which clashed with the
-- k column, so every call failed with "column reference k is ambiguous" (HTTP 400) and nothing was counted.
create or replace function public.usage_hit(p_keys text[]) returns void
language plpgsql security definer set search_path = public as $$
declare v_key text;
begin
  if p_keys is null or coalesce(array_length(p_keys, 1), 0) = 0 or array_length(p_keys, 1) > 12 then return; end if;
  foreach v_key in array p_keys loop
    if v_key ~ '^(open|tab:[a-z]{2,12}|feat:[a-z]{2,16})$' then
      insert into public.usage_daily as u (day, k, n) values (current_date, v_key, 1)
      on conflict (day, k) do update set n = u.n + 1 where u.n < 1000000;
    end if;
  end loop;
end $$;
create or replace function public.send_feedback(p_kind text, p_msg text, p_screen text, p_ver text, p_contact text) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  if p_kind not in ('bug','idea','other') or p_msg is null or char_length(btrim(p_msg)) < 3 then return false; end if;
  if (select count(*) from feedback where created_at > now() - interval '1 day') >= 300 then return false; end if;
  insert into feedback(kind, msg, screen, ver, contact)
  values (p_kind, left(btrim(p_msg), 1000), left(nullif(p_screen, ''), 20), left(nullif(p_ver, ''), 40), left(nullif(btrim(coalesce(p_contact, '')), ''), 120));
  return true;
end $$;
revoke all on function public.usage_hit(text[]) from public;
revoke all on function public.send_feedback(text, text, text, text, text) from public;
grant execute on function public.usage_hit(text[]) to anon, authenticated;
grant execute on function public.send_feedback(text, text, text, text, text) to anon, authenticated;
