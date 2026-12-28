-- Run when the human check ships (after h2ftrainer.com serves c52 or later). From then on these three can only be reached
-- through the human/ function, which wants a pass. Until then the live app still calls them directly.
revoke execute on function public.send_feedback(text, text, text, text, text) from anon, authenticated;
revoke execute on function public.create_squad(text, text) from anon, authenticated;
revoke execute on function public.join_squad(text, text, text) from anon, authenticated;
grant execute on function public.send_feedback(text, text, text, text, text) to service_role;
grant execute on function public.create_squad(text, text) to service_role;
grant execute on function public.join_squad(text, text, text) to service_role;
