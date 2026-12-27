create table public.members(user_id uuid primary key references auth.users, workspace_id uuid not null);
create table public.invitations(code text primary key, workspace_id uuid not null,
  expires timestamptz not null default now() + interval '2 days', used_by uuid);
create function public.my_workspace() returns uuid language sql stable security definer set search_path = public
  as $$ select workspace_id from members where user_id = auth.uid() $$;
create table public.items(id text primary key, workspace_id uuid not null default public.my_workspace(),
  kind text not null, title text not null, url text, added text, done_at text,
  deleted boolean not null default false, version int not null default 1,
  added_by uuid default auth.uid(), completed_by uuid, updated_at timestamptz not null default now());

create function public.touch() returns trigger language plpgsql as $$ begin
  new.version := old.version + 1; new.updated_at := now(); new.added_by := old.added_by;
  new.workspace_id := old.workspace_id;
  if new.done_at is distinct from old.done_at then
    new.completed_by := case when new.done_at is null then null else auth.uid() end; end if;
  return new; end $$;
create trigger touch before update on public.items for each row execute function public.touch();

create function public.create_workspace() returns uuid language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise 'Sign in first'; end if;
  insert into members values (auth.uid(), gen_random_uuid()) on conflict do nothing;
  return my_workspace();
end $$;
create function public.create_invite() returns text language plpgsql security definer set search_path = public as $$
declare c text := replace(gen_random_uuid()::text, '-', '');
begin
  if my_workspace() is null then raise 'No shared library'; end if;
  insert into invitations(code, workspace_id) values (c, my_workspace());
  return c;
end $$;
create function public.join_workspace(invite text) returns uuid language plpgsql security definer set search_path = public as $$
declare w uuid;
begin
  if auth.uid() is null or my_workspace() is not null then raise 'Sign in with an account that has no library'; end if;
  select workspace_id into w from invitations where code = invite and used_by is null and expires > now() for update;
  if w is null then raise 'Invalid or expired code'; end if;
  perform pg_advisory_xact_lock(hashtext(w::text));
  if (select count(*) from members where workspace_id = w) >= 2 then raise 'Library is full'; end if;
  insert into members values (auth.uid(), w);
  update invitations set used_by = auth.uid() where code = invite;
  return w;
end $$;

alter table public.members enable row level security;
alter table public.invitations enable row level security;
alter table public.items enable row level security;
create policy own_members on public.members for select to authenticated using (workspace_id = public.my_workspace());
create policy shared_items on public.items for all to authenticated
  using (workspace_id = public.my_workspace()) with check (workspace_id = public.my_workspace());
revoke all on public.members, public.invitations, public.items from anon, authenticated;
grant select on public.members to authenticated;
grant select, insert, update on public.items to authenticated;
revoke execute on function public.create_workspace(), public.create_invite(), public.join_workspace(text) from public, anon;
grant execute on function public.create_workspace(), public.create_invite(), public.join_workspace(text) to authenticated;
