//! Friends and enemies: tributes, offers of alliance and peace, and in the end betrayal.
use crate::chat::{Answer, Price};
use crate::classes::Class;
use crate::common::{News, Request};
use crate::computer::Computer;
use crate::dice::Dice;
use crate::game::{Game, progress};
use crate::place::fixed;
use serde::{Deserialize, Serialize};
use sim::commands::Command;
use sim::rules::Victory;
use std::collections::BTreeMap;

/// Added to the strength of a player when it is decided against whom to turn first.
const BETRAYAL_WEIGHT: f64 = 150.0;

const ALLY: i8 = 1;
const NEUTRAL: i8 = 0;
const ENEMY: i8 = -1;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
enum Status {
    Accepted,
    Declined,
    /// There was an agreement, but it was broken.
    Broken,
    WaitsForTribute,
}

/// What another player has asked for.
#[derive(Clone, Debug, Serialize, Deserialize)]
struct Received {
    stance: i8,
    status: Status,
    price: Option<Price>,
    warns_at: f64,
    is_warned: bool,
}

impl Received {
    fn new(stance: i8, status: Status) -> Self {
        Self { stance, status, price: None, warns_at: 0.0, is_warned: false }
    }
}

/// What another player was asked for.
#[derive(Clone, Debug, Serialize, Deserialize)]
struct Sent {
    stance: i8,
    since: f64,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Diplomacy {
    next_tribute: f64,
    /// When it may ask for tributes again, at all and for a single resource.
    next_plea: f64,
    next_pleas: [f64; 4],
    /// When it will turn against its last friends.
    betrays_at: Option<f64>,
    received: BTreeMap<u8, Received>,
    sent: BTreeMap<u8, Sent>,
    next_offer: f64,
}

impl Diplomacy {
    pub fn new(dice: &mut Dice) -> Self {
        Self { next_tribute: 90.0, next_plea: 240.0, next_pleas: [0.0; 4], betrays_at: None, received: BTreeMap::new(), sent: BTreeMap::new(), next_offer: 120.0 + dice.between(10.0, 100.0) }
    }
}

/// How a player behaves towards another one.
fn stance_of(g: &Game, player: u8, towards: u8) -> i8 {
    g.world.players[player as usize].stances[towards as usize].signum()
}

fn count_objects(g: &Game, player: u8) -> usize {
    g.common.units[player as usize].len() + g.common.structures[player as usize].len()
}

/// Enemies with the wild animals and mutual allies with oneself, among them those who are defeated.
fn has_more_enemies(g: &Game) -> bool {
    let all = 0..g.world.players.len() as u8;
    all.clone().filter(|p| g.is_enemy(*p)).count() > all.filter(|p| g.is_mutual_ally(*p)).count()
}

impl Computer {
    /// Whoever is friendlier than oneself at the start is treated as if they had asked for the same.
    pub fn start_diplomacy(&mut self, g: &Game) {
        self.check_last_enemy(g);
        for player in g.players().filter(|p| *p != g.me) {
            if g.is_mutual_ally(player) {
                self.diplomacy.received.insert(player, Received::new(ALLY, Status::Accepted));
            } else if stance_of(g, player, g.me) == ALLY {
                self.answer_offer(g, player, ALLY);
            } else if stance_of(g, player, g.me) == NEUTRAL && g.is_enemy(player) {
                self.answer_offer(g, player, NEUTRAL);
            }
        }
    }

    pub fn update_diplomacy(&mut self, g: &Game, news: &[&News]) {
        self.diplomacy_news(g, news);
        if !self.hq.saves_resources && g.now > self.diplomacy.next_tribute {
            self.exchange_tributes(g);
        }
        if self.diplomacy.betrays_at.is_some_and(|time| g.now > time) {
            self.check_last_enemy(g);
        }
        self.remind_of_tributes(g);
        if g.player().team_locked || g.ceasefire_left().is_some() {
            return;
        }
        if g.now > self.diplomacy.next_offer {
            self.diplomacy.next_offer = g.now + 300.0 + self.dice.between(10.0, 100.0);
            let all = 0..g.world.players.len() as u8;
            let enemies = all.clone().filter(|p| g.is_enemy(*p)).count();
            let allies = all.filter(|p| g.is_mutual_ally(*p)).count();
            if enemies > 2 && allies < enemies - 1 && self.dice.chance(0.1) {
                self.make_offer(g);
            }
        }
        if !self.hq.saves_resources && g.population() > 70 {
            let expired: Vec<(u8, i8)> = self.diplomacy.sent.iter().filter(|(_, sent)| g.now > sent.since + 60.0).map(|(player, sent)| (*player, sent.stance)).collect();
            for (player, stance) in expired {
                self.revoke_offer(player, stance);
                self.diplomacy.sent.remove(&player);
            }
        }
    }

    /// Help allies who need something and ask for help.
    fn exchange_tributes(&mut self, g: &Game) {
        self.diplomacy.next_tribute = g.now + 30.0;
        let (total, available) = (g.resources(), self.available(g));
        let mut needs = None;
        for ally in g.players().filter(|p| g.is_exclusive_ally(*p) && g.is_active(*p)) {
            let other = &g.world.players[ally as usize];
            let gives = g.allied_victory() || count_objects(g, ally) < count_objects(g, g.me);
            let is_small = f64::from(other.population + other.reserved) < (0.5 * f64::from(g.population())).min(30.0);
            let have = other.resources.map(|r| r.to_f64());
            let mut gift = [0.0; 4];
            for r in 0..4 {
                if gives && available[r] > 200.0 && have[r] < 0.2 * available[r] {
                    gift[r] = (0.3 * available[r] - have[r]).floor();
                } else if gives && is_small && total[r] > 500.0 && have[r] < 100.0 {
                    gift[r] = 100.0;
                } else if available[r] == 0.0 && have[r] > total[r] + 600.0 && g.now >= self.diplomacy.next_plea.max(self.diplomacy.next_pleas[r]) {
                    let needs = needs.get_or_insert_with(|| self.needs(g));
                    if needs.iter().any(|n| n.resource == r && n.wanted > 0.0) {
                        self.diplomacy.next_plea = g.now + 90.0;
                        self.diplomacy.next_pleas[r] = g.now + 240.0;
                        self.ask_for_tribute(r);
                    }
                }
            }
            if gift.iter().any(|amount| *amount > 0.0) {
                self.announce_tribute(ally);
                self.send_tribute(ally, gift);
            }
        }
    }

    fn send_tribute(&mut self, to: u8, amounts: [f64; 4]) {
        self.orders.push(Command::Tribute { to, amounts: amounts.map(fixed) });
    }

    fn diplomacy_news(&mut self, g: &Game, news: &[&News]) {
        for item in news {
            match item {
                News::Tribute { from, to, amounts } if *to == g.me => self.receive_tribute(g, *from, amounts),
                News::Attacked { target, attacker, .. } => {
                    // Allies who fight on the own land are good allies.
                    let is_invader = g.object(*target).is_some_and(|o| g.is_enemy(o.owner) && g.at(o).is_some_and(|place| g.owner_of_land(place) == g.me));
                    if is_invader && g.object(*attacker).is_some_and(|o| g.is_exclusive_ally(o.owner)) {
                        self.trust(0.003);
                    }
                }
                _ => {}
            }
        }
        if news.iter().any(|n| matches!(n, News::Diplomacy { .. } | News::Defeated(_) | News::CeasefireEnded)) {
            self.check_last_enemy(g);
        }
        for item in news {
            match item {
                News::Defeated(player) => {
                    self.diplomacy.received.remove(player);
                    self.diplomacy.sent.remove(player);
                }
                News::Diplomacy { player, other } if *other == g.me => self.notice_stance(g, *player),
                News::Asked { from, request: Request::Diplomacy { to, stance } } if *to == g.me => {
                    self.answer_offer(g, *from, *stance);
                    if let Some(Received { status: Status::WaitsForTribute, price: Some(price), .. }) = self.diplomacy.received.get(from) {
                        self.requests.push(Request::Tribute { of: *from, resource: price.resource, amount: price.amount });
                    }
                }
                News::Asked { from, request: Request::Tribute { of, resource, amount } } if *of == g.me && *amount < self.available(g)[*resource] => {
                    let mut amounts = [0.0; 4];
                    amounts[*resource] = *amount;
                    self.send_tribute(*from, amounts);
                    self.diplomacy.next_tribute = g.now + 15.0;
                }
                _ => {}
            }
        }
    }

    fn trust(&mut self, more: f64) {
        let cooperative = &mut self.config.personality.cooperative;
        *cooperative = (*cooperative + more).min(1.0);
    }

    fn receive_tribute(&mut self, g: &Game, from: u8, amounts: &[f64; 4]) {
        if g.is_ally(from) {
            // Everything else is worth twice as much as food.
            self.trust(0.0001 * (amounts[0] + 2.0 * (amounts[1] + amounts[2] + amounts[3])));
            return;
        }
        let Some(received) = self.diplomacy.received.get_mut(&from).filter(|r| r.status == Status::WaitsForTribute) else { return };
        let Some(price) = &mut received.price else { return };
        let amount = amounts[price.resource];
        price.amount -= amount;
        if price.amount <= 0.0 {
            received.status = Status::Accepted;
            let stance = received.stance;
            self.change_stance(g, from, stance);
        } else if amount > 0.0 {
            (received.warns_at, received.is_warned) = (g.now + 60.0, false);
        }
    }

    /// Another player has changed how they behave towards the own people.
    fn notice_stance(&mut self, g: &Game, player: u8) {
        let stance = stance_of(g, player, g.me);
        if let Some(sent) = self.diplomacy.sent.remove(&player) {
            if stance == sent.stance {
                self.change_stance(g, player, sent.stance);
            }
            return;
        }
        let received = self.diplomacy.received.get_mut(&player);
        if let Some(received) = received.filter(|r| r.stance == ALLY && stance != ALLY || r.stance == NEUTRAL && stance == ENEMY) {
            received.status = match received.status {
                Status::Accepted | Status::Broken => Status::Broken,
                _ => Status::Declined,
            };
        } else if stance == ALLY && g.is_enemy(player) {
            let was_refused = self.diplomacy.received.get(&player).is_some_and(|r| matches!(r.status, Status::Declined | Status::Broken));
            self.answer_diplomacy(player, ALLY, if was_refused { Answer::Decline } else { Answer::DeclineSuggestNeutral }, None);
        } else if stance == ALLY && g.is_neutral(player) {
            self.answer_offer(g, player, ALLY);
        } else if stance == NEUTRAL && g.is_enemy(player) {
            self.answer_offer(g, player, NEUTRAL);
        }
    }

    /// If only the last man standing wins, turn against friends when there are no enemies left, first against the strongest.
    fn check_last_enemy(&mut self, g: &Game) {
        if g.player().team_locked || g.ceasefire_left().is_some() || g.allied_victory() && g.has_allies() {
            return;
        }
        let active = || g.players().filter(|p| *p != g.me && g.is_active(*p));
        if active().any(|p| g.is_enemy(p)) {
            self.diplomacy.betrays_at = None;
            return;
        }
        if active().next().is_none() {
            return;
        }
        let Some(time) = self.diplomacy.betrays_at else {
            self.diplomacy.betrays_at = Some(g.now + self.dice.between(10.0, 110.0));
            return;
        };
        if g.my_units().count() < 50 {
            self.diplomacy.betrays_at = Some(time + 60.0);
            return;
        }
        self.diplomacy.betrays_at = None;
        let mut most: Option<(f64, u8)> = None;
        for player in active() {
            let wonder = g.structures_of(player).find(|o| g.has_victory(Victory::Wonder) && g.is(&o.kind, Class::Wonder)).map(progress);
            if wonder == Some(None) {
                most = Some((f64::MAX, player));
                break;
            }
            let mut value = count_objects(g, player) as f64;
            if g.is_neutral(player) {
                value += BETRAYAL_WEIGHT;
            }
            if let Some(Some(progress)) = wonder {
                value += 2.5 * progress + BETRAYAL_WEIGHT;
            }
            if g.has_victory(Victory::CaptureTheRelic) {
                value += BETRAYAL_WEIGHT * g.objects(&g.common.relics).filter(|o| o.owner == player).count() as f64;
            }
            if most.is_none_or(|(best, _)| value >= best) {
                most = Some((value, player));
            }
        }
        let Some((_, player)) = most else { return };
        self.change_stance(g, player, ENEMY);
        if let Some(received) = self.diplomacy.received.get_mut(&player).filter(|r| r.status != Status::Broken) {
            let (before, stance) = (received.status, received.stance);
            received.status = if before == Status::Accepted { Status::Broken } else { Status::Declined };
            if before == Status::WaitsForTribute {
                self.answer_diplomacy(player, stance, Answer::Decline, None);
            }
        }
        self.diplomacy.sent.remove(&player);
    }

    /// Decide about the wish of another player to become an ally or neutral.
    fn answer_offer(&mut self, g: &Game, player: u8, stance: i8) {
        if g.player().team_locked {
            return;
        }
        let before = self.diplomacy.received.get(&player).cloned();
        let more_enemies = has_more_enemies(g);
        let are_strangers = before.is_none() && g.player().civ != g.world.players[player as usize].civ;
        if are_strangers && self.dice.chance(0.6) || !more_enemies || self.attacks.enemy == Some(player) {
            self.diplomacy.received.insert(player, Received::new(stance, Status::Declined));
            self.answer_diplomacy(player, stance, Answer::Decline, None);
            return;
        }
        if let Some(before) = before.filter(|b| b.status != Status::Accepted && b.stance != ALLY) {
            let answer = match before.status {
                Status::Broken => Answer::DeclineRepeatedOffer,
                Status::WaitsForTribute => Answer::WaitingForTribute,
                _ => Answer::Decline,
            };
            self.answer_diplomacy(player, stance, answer, before.price.filter(|_| answer == Answer::WaitingForTribute));
            return;
        }
        let accepts = stance == ALLY && count_objects(g, player) < count_objects(g, g.me) && self.dice.chance(0.4) || stance == NEUTRAL && more_enemies && self.dice.chance(0.8);
        if accepts {
            self.change_stance(g, player, stance);
            self.diplomacy.received.insert(player, Received::new(stance, Status::Accepted));
            self.answer_diplomacy(player, stance, Answer::Accept, None);
            return;
        }
        let resource = self.needs(g).first().map_or(0, |need| need.resource);
        let price = Price { resource, amount: (g.my_units().count() as f64 * if stance == ALLY { 10.0 } else { 5.0 }).max(1000.0) };
        self.diplomacy.received.insert(player, Received { stance, status: Status::WaitsForTribute, price: Some(price), warns_at: g.now + 60.0, is_warned: false });
        self.answer_diplomacy(player, stance, Answer::AcceptWithTribute, Some(price));
    }

    fn change_stance(&mut self, g: &Game, player: u8, stance: i8) {
        if g.is_enemy(player) && stance != ENEMY {
            self.cancel_attacks_against(g, player);
        }
        self.orders.push(Command::Diplomacy { to: player, stance });
        self.announce_diplomacy(player, stance);
    }

    /// Remind players of a tribute once, and then break off.
    fn remind_of_tributes(&mut self, g: &Game) {
        let late: Vec<u8> = self.diplomacy.received.iter().filter(|(_, r)| r.status == Status::WaitsForTribute && g.now > r.warns_at).map(|(player, _)| *player).collect();
        for player in late {
            let Some(received) = self.diplomacy.received.get_mut(&player) else { continue };
            let (stance, price) = (received.stance, received.price);
            if received.is_warned {
                self.diplomacy.received.remove(&player);
                self.answer_diplomacy(player, stance, Answer::Decline, None);
            } else {
                (received.is_warned, received.warns_at) = (true, g.now + 60.0);
                self.answer_diplomacy(player, stance, Answer::WaitingForTribute, price);
            }
        }
    }

    /// Offer an alliance or peace to somebody with many of the own enemies.
    fn make_offer(&mut self, g: &Game) {
        let mut best: Option<(usize, u8)> = None;
        for player in g.players().filter(|p| *p != g.me && !g.is_mutual_ally(*p) && g.is_active(*p)) {
            let was_declined = self.diplomacy.received.get(&player).is_some_and(|r| r.status == Status::Declined);
            if was_declined || self.attacks.enemy == Some(player) || self.diplomacy.sent.contains_key(&player) {
                continue;
            }
            let enemies = g.players().filter(|other| stance_of(g, player, *other) == ENEMY && g.is_enemy(*other) && g.is_active(*other)).count();
            if best.is_none_or(|(most, _)| enemies >= most) {
                best = Some((enemies, player));
            }
        }
        let Some((_, player)) = best else { return };
        let stance = if g.is_neutral(player) { ALLY } else { NEUTRAL };
        self.diplomacy.sent.insert(player, Sent { stance, since: g.now });
        self.requests.push(Request::Diplomacy { to: player, stance });
        self.offer_diplomacy(player, stance);
    }
}
