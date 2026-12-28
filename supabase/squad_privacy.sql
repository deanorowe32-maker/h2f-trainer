-- Live squads without names (app c54). The server keeps a roster number, never a name, whatever app version is asking.
create or replace function public._label(n text) returns text language sql immutable set search_path to '' as $$
  select case when btrim(coalesce(n,'')) ~ '^#[1-9][0-9]{0,2}$' then btrim(n) else 'Soldier' end $$;
revoke execute on function public._label(text) from public, anon, authenticated;

create or replace function public.join_squad(p_code text, p_member_key text, p_name text) returns json language plpgsql security definer set search_path to '' as $$
declare h text := public._h(p_member_key); n text := public._label(p_name);
  c text := upper(regexp_replace(coalesce(p_code,''), '[^A-Za-z0-9]', '', 'g')); s public.squads;
begin
  perform public._cleanup();
  select * into s from public.squads where join_code = c;
  if not found then return null; end if;
  if exists (select 1 from public.blocked where squad_id = s.id and member_hash = h) then return null; end if;
  if not exists (select 1 from public.members where squad_id = s.id and member_hash = h) then
    if (select count(*) from public.members where squad_id = s.id) >= 60 then raise exception 'squad full'; end if;
    if (select count(*) from public.members) >= 20000 then raise exception 'capacity'; end if;
  end if;
  insert into public.members(squad_id, member_hash, name) values (s.id, h, n)
    on conflict (squad_id, member_hash) do update set name = excluded.name, updated_at = now();
  return json_build_object('squad_id', s.id, 'squad_name', s.name);
end $$;

create or replace function public.push_summary(p_squad uuid, p_member_key text, p_name text, p_summary jsonb) returns timestamptz language plpgsql security definer set search_path to '' as $$
declare t timestamptz; n text := public._label(p_name);
begin
  if p_summary is null or jsonb_typeof(p_summary) <> 'object' or octet_length(p_summary::text) > 8192 then raise exception 'bad summary'; end if;
  perform public._cleanup();
  -- 'n' (name) and 'id' are dropped here too, in case an older app sends them
  update public.members set summary = p_summary - 'n' - 'id', name = case when n = 'Soldier' then name else n end, updated_at = now()
    where squad_id = p_squad and member_hash = public._h(p_member_key) returning updated_at into t;
  return t;
end $$;

-- Data deletes itself: a Soldier 30 days after their last update, a squad 90 days after its leader last looked.
create or replace function public._cleanup() returns void language sql security definer set search_path to '' as $$
  delete from public.members where updated_at < now() - interval '30 days';
  delete from public.squads where seen_at < now() - interval '90 days'; $$;
-- every night, so it happens even when nobody opens the app
select cron.schedule('h2f-squad-cleanup', '17 3 * * *', 'select public._cleanup()');
