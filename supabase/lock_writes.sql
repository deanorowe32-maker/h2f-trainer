-- Applied 2026-12-28, once h2ftrainer.com served c52. These three can only be reached through the human/ function, which
-- wants a pass.
revoke execute on function public.send_feedback(text, text, text, text, text) from public, anon, authenticated;
revoke execute on function public.create_squad(text, text) from public, anon, authenticated;
revoke execute on function public.join_squad(text, text, text) from public, anon, authenticated;
grant execute on function public.send_feedback(text, text, text, text, text) to service_role;
grant execute on function public.create_squad(text, text) to service_role;
grant execute on function public.join_squad(text, text, text) to service_role;
