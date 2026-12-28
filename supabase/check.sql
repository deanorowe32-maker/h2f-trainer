-- Runs every server function the app calls, for real: as an anonymous visitor, or as the human/ function for the three
-- writes that need a human check (a visitor must be refused those). It always ends with an error on
-- purpose: that undoes everything it wrote. "SERVER CHECKS OK" in that message means pass; anything else is a bug.
do $$
declare sq json; sq2 json; j json; sid uuid; mid uuid; code text; b boolean; r text; ts timestamptz; done int := 0; before_n int; after_n int;
begin
  select count(*) into before_n from feedback;
  if has_function_privilege('anon', 'public.create_squad(text,text)', 'execute') or has_function_privilege('anon', 'public.join_squad(text,text,text)', 'execute')
     or has_function_privilege('anon', 'public.send_feedback(text,text,text,text,text)', 'execute') then raise exception 'FAIL a visitor can skip the human check'; end if;
  set local role service_role;
  sq := public.create_squad(p_name => 'Check Squad', p_leader_key => repeat('a1', 32)); done := done + 1;
  set local role anon;
  j := public.my_squad(p_leader_key => repeat('a1', 32)); done := done + 1;
  if j is null then raise exception 'FAIL my_squad found nothing after create_squad: %', sq; end if;
  reset role;
  select id, join_code into sid, code from squads where name = 'Check Squad' order by created_at desc limit 1;
  if sid is null then raise exception 'FAIL create_squad saved nothing: %', sq; end if;
  set local role service_role;
  sq2 := public.join_squad(p_code => code, p_member_key => repeat('b2', 32), p_name => '#7'); done := done + 1;
  reset role;
  select id into mid from members where squad_id = sid limit 1;
  if mid is null then raise exception 'FAIL join_squad saved nobody: %', sq2; end if;
  set local role anon;
  r := public.member_status(p_squad => sid, p_member_key => repeat('b2', 32)); done := done + 1;
  ts := public.push_summary(p_squad => sid, p_member_key => repeat('b2', 32), p_name => 'SGT Checker', p_summary => '{"v":1,"n":"SGT Checker"}'::jsonb); done := done + 1;
  if ts is null then raise exception 'FAIL push_summary refused a real member'; end if;
  reset role;
  if exists (select 1 from members where squad_id = sid and (name !~ '^(#[0-9]{1,3}|Soldier)$' or summary ? 'n')) then raise exception 'FAIL a name reached the server'; end if;
  set local role anon;
  j := public.leader_roster(p_squad => sid, p_leader_key => repeat('a1', 32)); done := done + 1;
  if j is null or j::text not like '%#7%' then raise exception 'FAIL leader_roster is missing the member: %', j; end if;
  if (public.leader_roster(p_squad => sid, p_leader_key => repeat('d4', 32)))::text like '%#7%' then raise exception 'FAIL leader_roster shows members to the wrong key'; end if;
  r := public.reset_code(p_squad => sid, p_leader_key => repeat('a1', 32)); done := done + 1;
  if r is null or r = code then raise exception 'FAIL reset_code kept the old code'; end if;
  b := public.leave_squad(p_squad => sid, p_member_key => repeat('b2', 32)); done := done + 1;
  if b is not true then raise exception 'FAIL leave_squad returned %', b; end if;
  set local role service_role;
  sq2 := public.join_squad(p_code => r, p_member_key => repeat('c3', 32), p_name => 'Second');
  reset role;
  select id into mid from members where squad_id = sid limit 1;
  set local role anon;
  b := public.remove_member(p_squad => sid, p_leader_key => repeat('a1', 32), p_member => mid); done := done + 1;
  if b is not true then raise exception 'FAIL remove_member returned %', b; end if;
  b := public.delete_squad(p_squad => sid, p_leader_key => repeat('a1', 32)); done := done + 1;
  if b is not true then raise exception 'FAIL delete_squad returned %', b; end if;
  perform public.usage_hit(p_keys => array['feat:selfcheck', 'feat:selfcheck']); done := done + 1;
  set local role service_role;
  b := public.send_feedback(p_kind => 'bug', p_msg => 'server check', p_screen => 'today', p_ver => 'check', p_contact => null); done := done + 1;
  if b is not true then raise exception 'FAIL send_feedback returned %', b; end if;
  set local role anon;
  b := public.report_error(p_msg => 'server check', p_screen => 'today', p_ver => 'c0', p_dev => 'check');
  b := b and public.report_error(p_msg => 'server check', p_screen => 'today', p_ver => 'c0', p_dev => 'check'); done := done + 1;
  if b is not true then raise exception 'FAIL report_error returned %', b; end if;
  reset role;
  if (select n from usage_daily where day = current_date and k = 'feat:selfcheck') is distinct from 2 then raise exception 'FAIL usage_hit did not count to 2'; end if;
  if (select n from app_errors where day = current_date and ver = 'c0' and msg = 'server check') is distinct from 2 then raise exception 'FAIL report_error did not count to 2'; end if;
  select count(*) into after_n from feedback;
  if after_n <> before_n + 1 then raise exception 'FAIL send_feedback saved % rows', after_n - before_n; end if;
  raise exception 'SERVER CHECKS OK, % functions, nothing kept', done;
end $$;
