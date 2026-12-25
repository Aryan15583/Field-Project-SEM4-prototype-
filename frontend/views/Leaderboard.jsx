"use client";

import Link from "next/link";
import { Fragment, useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ErrorNote, Icon, nameTint, PageTitle, Spinner } from "@/components/ui";

const MEDALS = ["🥇", "🥈", "🥉"];
const TABS = [
  ["league", "My league"],
  ["global", "Everyone"],
  ["friends", "Friends"],
];
// one colour per tier, Byte -> Petabyte
const TIER_TINTS = ["tint-orange", "tint-sky", "tint-gold", "tint-teal", "tint-violet", "tint-pink"];

function TierBadge({ index, name, size = "h-12 w-12 text-base" }) {
  return (
    <span className={`${TIER_TINTS[index] ?? ""} grid ${size} shrink-0 place-items-center rounded-2xl bg-primary font-black text-on-primary shadow-[0_3px_0_rgb(var(--primary-strong))]`} aria-hidden="true">
      {name.slice(0, name === "Byte" ? 1 : 2).toUpperCase()}
    </span>
  );
}

/** Your tier, the ladder of all tiers, and how many move up / down this week. */
function TierCard({ league }) {
  const { tier, tiers, promote, demote } = league;
  return (
    <div className={`${TIER_TINTS[tier.index] ?? ""} card card-accent space-y-4 p-5`}>
      <div className="flex items-center gap-4">
        <TierBadge index={tier.index} name={tier.name} />
        <div className="min-w-0">
          <p className="text-xs font-black uppercase tracking-widest text-muted">
            Your league{league.debug && <span className="chip ml-2 bg-gold/20 normal-case tracking-normal text-ink">Debug: every tier unlocked</span>}
          </p>
          <h2 className="text-2xl font-black text-primary">{tier.name}</h2>
          <p className="text-sm font-semibold text-muted">
            {promote ? `Top ${promote} move up to ${tier.next}` : "The top league - stay in it!"}
            {demote ? ` · bottom ${demote} drop to ${tier.prev}` : ""}
          </p>
        </div>
      </div>
      <ol className="flex items-center gap-1" aria-label="League tiers">
        {tiers.map((name, i) => (
          <li key={name} className="flex flex-1 flex-col items-center gap-1" aria-current={i === tier.index ? "step" : undefined}>
            <span className={`h-2 w-full rounded-full ${i <= tier.index ? `${TIER_TINTS[i]} bg-primary` : "bg-line"}`} />
            <span className={`hidden text-[0.65rem] font-bold sm:block ${i === tier.index ? "text-ink" : "text-muted"}`}>{name}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

/** How last week ended: promoted, held on, or dropped. Shown until dismissed (once per week). */
function LastResult({ result }) {
  const key = `cg_league_seen_${result.week}`;
  const [hidden, setHidden] = useState(true);
  useEffect(() => {
    try {
      setHidden(localStorage.getItem(key) === "1");
    } catch {
      setHidden(false);
    }
  }, [key]);
  if (hidden) return null;
  const text =
    result.outcome === "up"
      ? `You finished #${result.rank} last week and moved up to ${result.to}!`
      : result.outcome === "down"
        ? `You finished #${result.rank} last week and dropped to ${result.to}. Win it back this week!`
        : `You finished #${result.rank} last week and stayed in ${result.to}.`;
  const close = () => {
    setHidden(true);
    try {
      localStorage.setItem(key, "1");
    } catch {
      /* ignore */
    }
  };
  return (
    <div role="status" className="card flex items-center gap-3 p-4">
      <span className="text-2xl" aria-hidden="true">{result.outcome === "up" ? "🎉" : result.outcome === "down" ? "💪" : "👍"}</span>
      <p className="flex-1 text-sm font-bold">{text}</p>
      <button type="button" className="btn-ghost px-3 py-1 text-xs" onClick={close}>
        OK
      </button>
    </div>
  );
}

function Avatar({ name, url, size = "h-10 w-10" }) {
  if (url) return <img src={url} alt="" referrerPolicy="no-referrer" className={`${size} rounded-full object-cover`} />;
  return <span className={`grid ${size} shrink-0 place-items-center rounded-full bg-primary/15 font-black text-primary ${nameTint(name)}`}>{name.slice(0, 1).toUpperCase()}</span>;
}

/** "ABCD2345" -> "ABCD-2345": easier to read out or type. */
const pretty = (code) => (code ? `${code.slice(0, 4)}-${code.slice(4)}` : "");

function ZoneLine({ children, tone }) {
  return (
    <li className={`flex items-center gap-2 px-4 py-1.5 text-xs font-black uppercase tracking-widest sm:px-5 ${tone}`} aria-hidden="true">
      {children}
    </li>
  );
}

function Board({ entries, scope, onFollow }) {
  if (entries.length === 0) return <p className="card p-8 text-center text-muted">No XP earned this week yet - be the first!</p>;
  const lastUp = entries.findLastIndex((e) => e.zone === "up");
  const firstDown = entries.findIndex((e) => e.zone === "down");
  return (
    <ol className="card divide-y-2 divide-line overflow-hidden">
      {entries.map((e, i) => (
        <Fragment key={e.code}>
        {i === firstDown && <ZoneLine tone="bg-bad/10 text-bad">▼ Demotion zone</ZoneLine>}
        <li className={`flex items-center gap-3 px-4 py-3 sm:gap-4 sm:px-5 ${e.me ? "bg-primary/10" : ""}`}>
          <span className="w-8 shrink-0 text-center text-lg font-black text-muted">{MEDALS[e.rank - 1] || e.rank}</span>
          <Avatar name={e.name} url={e.avatar_url} />
          <span className="min-w-0 flex-1">
            <span className={`block truncate font-bold ${e.me ? "text-primary" : ""}`}>
              {e.name} {e.me && <span className="text-xs">(you)</span>}
            </span>
            {e.streak > 0 && (
              <span className="flex items-center gap-1 text-xs font-bold text-muted">
                <Icon name="flame" className="h-3.5 w-3.5 text-flame" /> {e.streak}-day streak
              </span>
            )}
          </span>
          {scope !== "friends" && !e.me && !e.following && (
            <button className="chip shrink-0 border-2 border-line text-xs text-primary hover:bg-surface" onClick={() => onFollow(e.code)} aria-label={`Follow ${e.name}`}>
              + Follow
            </button>
          )}
          <span className="shrink-0 font-black text-muted">{e.xp} XP</span>
          {e.zone && <span className="sr-only">{e.zone === "up" ? "(promotion zone)" : "(demotion zone)"}</span>}
        </li>
        {i === lastUp && <ZoneLine tone="bg-primary/10 text-primary">▲ Promotion zone above</ZoneLine>}
        </Fragment>
      ))}
    </ol>
  );
}

function InviteCard({ invite, onFollow, onDone }) {
  const [error, setError] = useState("");
  return (
    <div className="card border-primary p-5" role="status">
      <div className="flex items-center gap-3">
        <Avatar name={invite.name} url={invite.avatar_url} size="h-12 w-12" />
        <p className="min-w-0 flex-1 font-bold">
          {invite.following ? `You already follow ${invite.name}.` : `${invite.name} invited you to be friends on Codeingo.`}
        </p>
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        {!invite.following && (
          <button className="btn-primary flex-1" onClick={() => onFollow(invite.code).then(onDone, (e) => setError(e.message))}>
            Follow {invite.name}
          </button>
        )}
        <button className="btn-ghost flex-1" onClick={onDone}>
          {invite.following ? "OK" : "Not now"}
        </button>
      </div>
      <ErrorNote>{error}</ErrorNote>
    </div>
  );
}

function Friends({ friends, onFollow, onUnfollow }) {
  const [code, setCode] = useState("");
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");

  const add = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await onFollow(code);
      setCode("");
    } catch (err) {
      setError(err.message);
    }
  };

  const copyInvite = async () => {
    const link = `${window.location.origin}/leaderboard?add=${friends.code}`;
    try {
      if (navigator.share) await navigator.share({ title: "Learn to code with me on Codeingo", url: link });
      else {
        await navigator.clipboard.writeText(link);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }
    } catch {
      /* share sheet dismissed or clipboard blocked */
    }
  };

  return (
    <div className="space-y-4">
      <section className="card space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="label">Your friend code</p>
            <p className="font-mono text-2xl font-black tracking-wider">{pretty(friends.code)}</p>
            <p className="text-sm font-semibold text-muted">
              {friends.followers} follower{friends.followers === 1 ? "" : "s"}
            </p>
          </div>
          <button className="btn-ghost" onClick={copyInvite}>
            {copied ? "Link copied!" : "Share invite link"}
          </button>
        </div>
        <form onSubmit={add} className="flex gap-2">
          <input
            className="input font-mono uppercase placeholder:font-sans placeholder:normal-case"
            value={code}
            maxLength={20}
            onChange={(e) => setCode(e.target.value)}
            placeholder="Friend's code, e.g. ABCD-2345"
            aria-label="Friend's code"
            autoComplete="off"
          />
          <button className="btn-primary shrink-0" disabled={code.replace(/[^a-z0-9]/gi, "").length < 8}>
            Follow
          </button>
        </form>
        <ErrorNote>{error}</ErrorNote>
      </section>

      <section className="card overflow-hidden">
        <h2 className="border-b-2 border-line px-5 py-3 font-extrabold">Following ({friends.following.length})</h2>
        {friends.following.length === 0 ? (
          <p className="p-5 text-sm font-semibold text-muted">Follow friends to race them in your own weekly league. Share your invite link or add their code above.</p>
        ) : (
          <ul className="divide-y-2 divide-line">
            {friends.following.map((f) => (
              <li key={f.code} className="flex items-center gap-3 px-5 py-3">
                <Avatar name={f.name} url={f.avatar_url} />
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-bold">{f.name}</span>
                  <span className="text-xs font-bold text-muted">
                    {f.xp_week} XP this week{f.streak > 0 ? ` · ${f.streak}-day streak` : ""}
                    {f.follows_you ? " · follows you" : ""}
                  </span>
                </span>
                <button className="text-sm font-bold text-muted hover:text-red-500" onClick={() => onUnfollow(f.code)} aria-label={`Unfollow ${f.name}`}>
                  Unfollow
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

export default function Leaderboard() {
  const [scope, setScope] = useState("league");
  const [boards, setBoards] = useState({});
  const [league, setLeague] = useState(null);
  const [friends, setFriends] = useState(null);
  const [invite, setInvite] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [l, g, f, fr] = await Promise.all([
        api("/api/leaderboard?scope=league"),
        api("/api/leaderboard"),
        api("/api/leaderboard?scope=friends"),
        api("/api/friends"),
      ]);
      setLeague(l);
      setBoards({ league: l.entries, global: g.entries, friends: f.entries });
      setFriends(fr);
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    load();
    // invite links look like /leaderboard?add=CODE
    const add = new URLSearchParams(window.location.search).get("add");
    if (add) {
      setScope("friends");
      api(`/api/friends/lookup?code=${encodeURIComponent(add)}`)
        .then(setInvite)
        .catch((e) => setError(e.status === 400 ? "That's your own invite link - share it with a friend!" : e.message));
    }
  }, [load]);

  const follow = async (code) => {
    await api("/api/friends", { method: "POST", body: { code } });
    await load();
  };
  const unfollow = async (code) => {
    await api(`/api/friends/${encodeURIComponent(code)}`, { method: "DELETE" });
    await load();
  };
  const inviteDone = () => {
    setInvite(null);
    window.history.replaceState(null, "", "/leaderboard");
  };

  if (!friends && error) return <ErrorNote>{error}</ErrorNote>;
  if (!friends) return <Spinner />;

  return (
    <div className="tint-gold mx-auto max-w-2xl">
      <PageTitle icon="trophy" title="Weekly League" subtitle="Earn XP this week to climb the ranks. Resets every Monday." center />

      <Link href="/contests" className="tint-pink mb-5 flex items-center gap-4 rounded-3xl bg-primary p-4 text-on-primary shadow-[0_4px_0_rgb(var(--primary-strong))] transition-transform hover:-translate-y-0.5">
        <span className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl bg-white/20">
          <Icon name="bolt" className="h-6 w-6" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block font-extrabold">Weekly contests</span>
          <span className="block text-sm font-semibold opacity-90">10 questions, 10 minutes, a live leaderboard for every language.</span>
        </span>
        <span className="text-xl font-black" aria-hidden="true">›</span>
      </Link>

      <div className="mb-4 flex justify-center gap-2" role="tablist" aria-label="League">
        {TABS.map(([key, label]) => (
          <button
            key={key}
            role="tab"
            aria-selected={scope === key}
            onClick={() => setScope(key)}
            className={`chip border-2 border-b-4 transition-colors active:translate-y-[0.125rem] ${
              scope === key ? "border-primary bg-primary/10 text-primary" : "border-line text-muted hover:bg-surface"
            }`}
          >
            {key === "friends" && <Icon name="users" className="mr-1 inline h-4 w-4" />}
            {label}
          </button>
        ))}
      </div>

      {error && (
        <div className="mb-4">
          <ErrorNote>{error}</ErrorNote>
        </div>
      )}

      <div className="space-y-4">
        {invite && <InviteCard invite={invite} onFollow={follow} onDone={inviteDone} />}
        {scope === "league" && league?.last_result && <LastResult result={league.last_result} />}
        {scope === "league" && league && <TierCard league={league} />}
        <Board entries={boards[scope] || []} scope={scope} onFollow={(c) => follow(c).catch((e) => setError(e.message))} />
        {scope === "friends" && <Friends friends={friends} onFollow={follow} onUnfollow={unfollow} />}
      </div>
    </div>
  );
}
