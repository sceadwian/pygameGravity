"""v0.69: retirement and contract renewal (Career inherits LifeMixin).

Retirement (the user's rules): every player starts a career at 0 seasons; a season counts when they play at least
one match in it (league or cup); age plays no part. A player's career length is 9-12 seasons from the average of
their longevity attributes (lifespan, resilience, recovery, stamina, as in the roster: growth does not change it).
When a season closes, players who have reached their length retire: they leave their club (no payout) and never
come back. A player whose next season would be the last is shown as "Final season".

Renewal (the user's rules): while the season is on, a contract that ends this season can be renewed for one more
season at the higher rate (the larger of the current fee and the player's 1-season market fee), plus a renewal
fee paid now (RENEW_SHARE of the new fee, at least RENEW_MIN). Players in their final season cannot be renewed."""
import statistics

RETIRE_MIN, RETIRE_MAX = 9, 12
LONGEVITY = ('lifespan', 'resilience', 'recovery', 'stamina')
LONG_LOW, LONG_HIGH = 46, 73        # longevity average at or below LOW: 9 seasons; at or above HIGH: 12
RENEW_SHARE, RENEW_MIN = .25, 10_000
RENEW_KEEP = 0                      # v1.7: what a computer club must have left after a renewal and next season's fees


def career_length(character):
    m = statistics.mean(character.attributes.get(a, 50) for a in LONGEVITY)
    step = round((RETIRE_MAX-RETIRE_MIN)*(m-LONG_LOW)/(LONG_HIGH-LONG_LOW))
    return RETIRE_MIN+max(0, min(RETIRE_MAX-RETIRE_MIN, step))


class LifeMixin:
    @property
    def retired(self): return self.data.setdefault('retired', {})

    def length_of(self, character_id):
        ch = self.base.get(character_id) or self.people.get(character_id)
        return career_length(ch) if ch else RETIRE_MAX

    def seasons_played(self, character_id, upto=None):
        """Seasons (up to and including `upto`) in which the player played at least one match, league or cup."""
        out = set()
        for key in ('stats', 'cup_stats'):
            for s, lines in self.data.get(key, {}).items():
                t = lines.get(character_id)
                if t and t.get('matches') and (upto is None or int(s) <= upto): out.add(int(s))
        return len(out)

    def final_season(self, character_id):
        """True if the coming or current season would be the player's last."""
        if character_id in self.retired: return False
        return self.seasons_played(character_id, self.data['season']-1) >= self.length_of(character_id)-1

    def life_text(self, character_id):
        """'Retired after season 9', 'Final season (11 of 11)' or 'Season 3 of 10'."""
        r = self.retired.get(character_id)
        if r: return f'Retired after season {r["season"]} ({r["seasons"]} seasons played)'
        done = self.seasons_played(character_id, self.data['season']-1)
        n = self.length_of(character_id)
        return f'Final season ({n} of {n})' if done >= n-1 else f'Season {done+1} of {n}'

    def retire_after(self, season):
        """At close_season: everyone who has now played their career length retires. Returns their ids."""
        out = []
        for cid in sorted(self.base):
            if cid in self.retired or self.seasons_played(cid, season) < self.length_of(cid): continue
            club_id = self.club_of(cid)
            if club_id:
                self._leave(self.club(club_id), cid)
                del self.contracts[cid]
            if cid in self.data['free_agents']: self.data['free_agents'].remove(cid)
            self.listed.pop(cid, None)
            self.offers.pop(cid, None)
            self.retired[cid] = dict(season=season, club=club_id, seasons=self.seasons_played(cid, season))
            out.append(cid)
        self.data['retirements'] = dict(season=season, players=out)
        return out

    # --- renewal ------------------------------------------------------------------
    def expiring(self, club_id=None):
        """Players of the club (default yours) whose contract ends this season, retiring players included."""
        club_id = club_id or self.control
        season = self.data['season']
        return [cid for cid in self.squad(club_id) if self.contracts[cid]['until'] == season]

    def renew_terms(self, character_id):
        """(new season fee, renewal fee paid now)."""
        from career import season_fee, round_k
        k = self.contracts[character_id]
        fee = max(k['fee'], season_fee(self.people[character_id], 1))
        return fee, max(RENEW_MIN, round_k(fee*RENEW_SHARE))

    def can_renew(self, character_id):
        k = self.contracts.get(character_id)
        if k is None or k['club'] != self.control: return 'Not in your squad.'
        if self.phase != 'season': return 'Contracts are renewed during the season.'
        if k['until'] != self.data['season']: return 'The contract does not end this season.'
        if self.final_season(character_id): return 'Retires at the end of this season.'
        cash = self.club(self.control)['cash']
        if cash < 0: return 'The club is in debt.'
        if cash < self.renew_terms(character_id)[1]: return 'Not enough money.'
        return None

    def renew(self, character_id):
        """One more season at the higher rate; the renewal fee is paid now. Returns the fee paid."""
        reason = self.can_renew(character_id)
        if reason: raise ValueError(reason)
        return self._extend(character_id)

    def club_renewals(self):
        """v1.7 (the user): when a season closes, every computer club renews one player whose contract ends, the
        strongest, on the same terms as yours; the others leave. So squads keep changing but key players stay
        longer. A club that cannot pay (the renewal fee, then next season's fees, with RENEW_KEEP left over)
        tries its next best. Returns the players renewed."""
        from career import strength
        season, out = self.data['season'], []
        for club in self.clubs:
            cid = club['id']
            if cid == self.control: continue
            due = sum(k['fee'] for k in self.contracts.values() if k['club'] == cid and k['until'] > season)
            for x in sorted(self.expiring(cid), key=lambda x: (-strength(self.people[x]), x)):
                fee, now = self.renew_terms(x)
                if self.final_season(x) or club['cash']-now-due-fee < RENEW_KEEP: continue
                self._extend(x)
                out.append(x)
                break
        return out

    def _extend(self, character_id):
        fee, now = self.renew_terms(character_id)
        k = self.contracts[character_id]
        k['until'] += 1
        k['fee'] = fee
        k['seasons'] += 1
        k['renewed'] = self.data['season']
        self.data['contract_log'].setdefault(character_id, []).append(
            dict(club=k['club'], start=self.data['season']+1, until=k['until'], fee=fee, seasons=1, fill_in=False,
                 renewal=True))
        self.pay(k['club'], -now, 'renewal', f'{self.people[character_id].name}: renewed for season {k["until"]}')
        return now
