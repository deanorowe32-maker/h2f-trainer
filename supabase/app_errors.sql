-- Anonymous crash reports from the app (migration app_errors). One row per day, app version and distinct problem.
-- No device id, name or logged data; the app strips quoted text and numbers from the message before sending.
create table if not exists public.app_errors(
  day date not null default current_date,
  ver text not null default '',
  msg text not null,
  screen text not null default '',
  dev text not null default '',
  n int not null default 1,
  first_at timestamptz not null default now(),
  last_at timestamptz not null default now(),
  primary key (day, ver, msg, screen)
);
alter table public.app_errors enable row level security;
create or replace function public.report_error(p_msg text, p_screen text, p_ver text, p_dev text) returns boolean
language plpgsql security definer set search_path = public as $$
declare v_msg text := left(btrim(coalesce(p_msg, '')), 300);
        v_screen text := left(regexp_replace(coalesce(p_screen, ''), '[^a-z]', '', 'g'), 20);
        v_ver text := left(regexp_replace(coalesce(p_ver, ''), '[^a-z0-9]', '', 'g'), 12);
begin
  if char_length(v_msg) < 3 then return false; end if;
  -- keep the table small even if someone floods it: 200 different problems a day
  if not exists (select 1 from app_errors a where a.day = current_date and a.ver = v_ver and a.msg = v_msg and a.screen = v_screen)
     and (select count(*) from app_errors a where a.day = current_date) >= 200 then return false; end if;
  insert into app_errors as e (ver, msg, screen, dev) values (v_ver, v_msg, v_screen, left(coalesce(p_dev, ''), 40))
  on conflict (day, ver, msg, screen) do update set n = least(e.n + 1, 1000000), last_at = now();
  return true;
end $$;
revoke all on function public.report_error(text, text, text, text) from public;
grant execute on function public.report_error(text, text, text, text) to anon, authenticated;
