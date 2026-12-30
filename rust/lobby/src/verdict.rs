//! Decides how a rated match has ended, from what both games report. One of them alone could say anything.

use serde::{Deserialize, Serialize};

/// So long the server waits for the second report if the first one says enough.
pub const SHORT_WAIT: i64 = 60;
/// Whoever leaves breaks the connection of the other one too, who reports that at nearly the same time.
const TOGETHER: i64 = 15;
/// If both leave, the one who went first by more than this has given up.
const FIRST: i64 = 3;
/// A match that nobody has reported about is forgotten after this time.
pub const FORGOTTEN: i64 = 12 * 3600;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Outcome {
    Won,
    Lost,
    /// Left the match without waiting for its end. That is a defeat.
    Left,
    /// The connection to the match broke.
    Cut,
    /// The host has thrown this player out.
    ThrownOut,
    /// The two games do not agree about what has happened.
    Disputed,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Side {
    pub name: String,
    #[serde(default)]
    pub civ: String,
    pub outcome: Option<Outcome>,
    pub at: i64,
    /// Wanted to come back after the connection broke, but could not get in, or had to go against their will.
    pub kept_out: bool,
    /// Since when this player is not in the lobby.
    #[serde(default)]
    pub gone: Option<i64>,
}

impl Side {
    pub fn new(name: &str, civ: &str) -> Self {
        Self { name: name.to_lowercase(), civ: civ.to_string(), outcome: None, at: 0, kept_out: false, gone: None }
    }

    /// Since when nothing is known about this player, if that is so.
    fn away(&self) -> Option<i64> {
        match self.outcome {
            Some(Outcome::Cut) => Some(self.at),
            None => self.gone,
            _ => None,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Rated {
    /// Who shows the match in the list. Does not have to play in it.
    #[serde(default)]
    pub host: String,
    pub sides: [Side; 2],
    pub started: i64,
    pub seconds: i64,
    /// When the match has disappeared from the list.
    pub closed: Option<i64>,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Verdict {
    Open,
    /// Numbers of the winner and the loser among the sides.
    Rate(usize, usize),
    Void(&'static str),
}

/// What the operator decides, in seconds.
#[derive(Debug, Clone, Copy)]
pub struct Rules {
    /// So long somebody may stay away before the match goes to the other one.
    pub absent: i64,
    /// Matches that are over sooner do not count.
    pub shortest: i64,
}

impl Rated {
    pub fn new(host: &str, one: Side, other: Side, now: i64) -> Self {
        Self { host: host.to_lowercase(), sides: [one, other], started: now, seconds: 0, closed: None }
    }

    pub fn side(&mut self, name: &str) -> Option<&mut Side> {
        let lower = name.to_lowercase();
        self.sides.iter_mut().find(|s| s.name == lower)
    }

    /// Note what a player reports. What has been said about the end stays, only a broken connection can be mended.
    pub fn report(&mut self, name: &str, outcome: Outcome, seconds: i64, now: i64) -> bool {
        let Some(side) = self.side(name) else { return false };
        if !matches!(side.outcome, None | Some(Outcome::Cut)) {
            return false;
        }
        if outcome == Outcome::ThrownOut {
            side.kept_out = true;
        }
        // A connection that is known to be broken since a while does not break anew.
        if side.outcome != Some(Outcome::Cut) || !matches!(outcome, Outcome::Cut | Outcome::ThrownOut) {
            side.at = now;
        }
        side.outcome = Some(if outcome == Outcome::ThrownOut { Outcome::Cut } else { outcome });
        // A match can run faster than the clock, but not so much.
        self.seconds = self.seconds.max(seconds).min((now - self.started) * 10);
        true
    }

    /// Somebody comes back to the lobby. Whether they are still in the match has to be said by their game, which may have crashed.
    pub fn came(&mut self, name: &str, now: i64) {
        if let Some(side) = self.side(name) {
            let since = side.gone.take().unwrap_or(now);
            if side.outcome.is_none() {
                side.outcome = Some(Outcome::Cut);
                side.at = since;
            }
        }
    }

    /// Somebody is in the match again.
    pub fn returned(&mut self, name: &str) {
        if let Some(side) = self.side(name) {
            side.kept_out = false;
            if side.outcome == Some(Outcome::Cut) {
                side.outcome = None;
            }
        }
    }

    /// Who is said to have lost without having said anything about it.
    pub fn unheard(&self) -> Option<&str> {
        let [a, b] = &self.sides;
        [(a, b), (b, a)].into_iter().find(|(one, other)| one.outcome == Some(Outcome::Won) && other.outcome.is_none()).map(|(_, other)| other.name.as_str())
    }

    pub fn verdict(&self, now: i64, rules: Rules) -> Verdict {
        let verdict = self.judge(now, rules.absent);
        let over = self.sides.iter().filter(|s| s.outcome.is_some()).map(|s| s.at).max().unwrap_or(now);
        if matches!(verdict, Verdict::Rate(..)) && over - self.started < rules.shortest { Verdict::Void("short") } else { verdict }
    }

    fn judge(&self, now: i64, absent: i64) -> Verdict {
        use Outcome::{Cut, Disputed, Left, Lost, Won};
        if self.sides.iter().any(|s| s.outcome == Some(Disputed)) {
            return Verdict::Void("disputed");
        }
        for (one, other) in [(0, 1), (1, 0)] {
            let (a, b) = (&self.sides[one], &self.sides[other]);
            match (a.outcome, b.outcome) {
                (Some(Won), Some(Lost | Left)) => return Verdict::Rate(one, other),
                (Some(Won), Some(Won)) => return Verdict::Void("disagreement"),
                (Some(Left), Some(Left)) if a.at - b.at >= FIRST => return Verdict::Rate(one, other),
                (Some(Lost | Left), Some(Lost | Left)) if (a.at - b.at).abs() < FIRST || a.outcome != b.outcome || a.outcome == Some(Lost) => return Verdict::Void("draw"),
                // Nobody says such a thing against oneself without a reason.
                (Some(Lost), None | Some(Cut)) if now - a.at >= SHORT_WAIT => return Verdict::Rate(other, one),
                (Some(Left), None | Some(Cut)) if now - a.at >= SHORT_WAIT => {
                    // Whoever goes because the other one has disappeared has not given up.
                    let waited = b.away().map_or(0, |since| a.at - since);
                    return if waited < TOGETHER || waited < absent && b.kept_out {
                        Verdict::Rate(other, one)
                    } else if waited < absent {
                        Verdict::Void("aborted")
                    } else if b.kept_out {
                        Verdict::Void("kept_out")
                    } else {
                        Verdict::Rate(one, other)
                    };
                }
                (Some(Won), None | Some(Cut)) => {
                    if b.kept_out {
                        return Verdict::Void("kept_out");
                    }
                    match b.away() {
                        // Whoever stays away has lost, but gets some time to come back.
                        Some(since) if now - since >= absent => return Verdict::Rate(one, other),
                        // Whoever is there has been asked and would say so.
                        None if now - a.at >= absent => return Verdict::Void("disagreement"),
                        _ => {}
                    }
                }
                _ => {}
            }
        }
        let nobody_knows = self.sides.iter().all(|s| matches!(s.outcome, None | Some(Cut)));
        if nobody_knows && self.closed.is_some_and(|at| now - at >= absent) || now - self.started >= FORGOTTEN {
            return Verdict::Void("aborted");
        }
        Verdict::Open
    }
}

#[cfg(test)]
mod tests {
    use super::Outcome::*;
    use super::*;

    const RULES: Rules = Rules { absent: 300, shortest: 180 };

    fn after(reports: &[(&str, Outcome, i64)]) -> Rated {
        let mut rated = Rated::new("anna", Side::new("Anna", "rome"), Side::new("ben", "gaul"), 0);
        for (name, outcome, at) in reports {
            assert!(rated.report(name, *outcome, *at, *at));
        }
        rated
    }

    #[test]
    fn both_agree() {
        assert_eq!(after(&[("anna", Won, 900), ("BEN", Lost, 901)]).verdict(901, RULES), Verdict::Rate(0, 1));
        assert_eq!(after(&[("anna", Left, 900), ("ben", Won, 901)]).verdict(901, RULES), Verdict::Rate(1, 0));
        assert_eq!(after(&[("anna", Won, 100), ("ben", Lost, 101)]).verdict(101, RULES), Verdict::Void("short"));
    }

    #[test]
    fn nobody_can_claim_a_victory_alone() {
        assert_eq!(after(&[("anna", Won, 900), ("ben", Won, 901)]).verdict(9999, RULES), Verdict::Void("disagreement"));
        assert_eq!(after(&[("anna", Lost, 900), ("ben", Lost, 900)]).verdict(901, RULES), Verdict::Void("draw"));
        // Ben is in the lobby and says nothing.
        let mut rated = after(&[("anna", Won, 5)]);
        assert_eq!(rated.unheard(), Some("ben"));
        assert_eq!((rated.verdict(304, RULES), rated.verdict(305, RULES)), (Verdict::Open, Verdict::Void("disagreement")));
        assert!(!rated.clone().report("anna", Lost, 0, 950) && !rated.clone().report("carl", Lost, 0, 950));
        // Ben has lost the connection to the lobby for a moment, long after the claim.
        rated.side("ben").unwrap().gone = Some(200);
        assert_eq!((rated.verdict(305, RULES), rated.verdict(499, RULES), rated.verdict(500, Rules { shortest: 0, ..RULES })), (Verdict::Open, Verdict::Open, Verdict::Rate(0, 1)));
        // The same with the connection to the match.
        let mut rated = after(&[("anna", Won, 5), ("ben", Cut, 900)]);
        assert_eq!(rated.verdict(901, RULES), Verdict::Open);
        rated.returned("ben");
        assert!(rated.report("ben", Disputed, 0, 930));
        assert_eq!(rated.verdict(930, RULES), Verdict::Void("disputed"));
    }

    #[test]
    fn who_gives_up_is_believed() {
        let rated = after(&[("ben", Lost, 900)]);
        assert_eq!((rated.verdict(930, RULES), rated.verdict(960, RULES)), (Verdict::Open, Verdict::Rate(0, 1)));
        // The one who went first has given up.
        assert_eq!(after(&[("ben", Left, 900), ("anna", Left, 920)]).verdict(920, RULES), Verdict::Rate(0, 1));
        assert_eq!(after(&[("anna", Left, 900), ("ben", Left, 901)]).verdict(920, RULES), Verdict::Void("draw"));
    }

    #[test]
    fn whoever_goes_because_nobody_is_there_does_not_lose() {
        // The host leaves, and that breaks the connection of the guest.
        for reports in [[("anna", Left, 900), ("ben", Cut, 901)], [("ben", Cut, 899), ("anna", Left, 900)]] {
            assert_eq!(after(&reports).verdict(960, RULES), Verdict::Rate(1, 0));
        }
        // The guest has disappeared, and the host waits for a while or long enough.
        for (left, verdict) in [(1000, Verdict::Void("aborted")), (1200, Verdict::Rate(0, 1))] {
            assert_eq!(after(&[("ben", Cut, 900), ("anna", Left, left)]).verdict(left + 60, RULES), verdict);
            let mut rated = after(&[("anna", Left, left)]);
            rated.side("ben").unwrap().gone = Some(900);
            assert_eq!(rated.verdict(left + 60, RULES), verdict);
        }
        // The host throws the guest out before the defeat, and goes.
        assert_eq!(after(&[("ben", ThrownOut, 900), ("anna", Left, 1000)]).verdict(1060, RULES), Verdict::Rate(1, 0));
        assert_eq!(after(&[("ben", ThrownOut, 900), ("anna", Won, 1000)]).verdict(1000, RULES), Verdict::Void("kept_out"));
    }

    #[test]
    fn a_broken_connection_can_be_mended() {
        let mut rated = after(&[("ben", Cut, 500)]);
        assert_eq!(rated.verdict(5000, RULES), Verdict::Open);
        rated.returned("Ben");
        assert_eq!(rated.sides[1].outcome, None);
        assert!(rated.report("ben", Won, 1000, 1000) && rated.report("anna", Lost, 1000, 1000));
        assert_eq!(rated.verdict(1000, RULES), Verdict::Rate(1, 0));
    }

    #[test]
    fn who_stays_away_loses_but_not_who_is_kept_out() {
        let mut rated = after(&[("ben", Cut, 500), ("anna", Won, 700)]);
        assert_eq!((rated.verdict(799, RULES), rated.verdict(800, RULES)), (Verdict::Open, Verdict::Rate(0, 1)));
        // Saying it again does not give more time.
        assert!(rated.report("ben", Cut, 0, 790));
        assert_eq!(rated.verdict(800, RULES), Verdict::Rate(0, 1));
        rated.side("ben").unwrap().kept_out = true;
        assert_eq!(rated.verdict(800, RULES), Verdict::Void("kept_out"));
    }

    #[test]
    fn a_match_without_an_end_does_not_count() {
        let mut rated = after(&[("ben", Cut, 500), ("anna", Cut, 500)]);
        assert_eq!(rated.verdict(9000, RULES), Verdict::Open);
        rated.closed = Some(510);
        assert_eq!((rated.verdict(809, RULES), rated.verdict(810, RULES)), (Verdict::Open, Verdict::Void("aborted")));
        assert_eq!(after(&[]).verdict(FORGOTTEN, RULES), Verdict::Void("aborted"));
    }
}
