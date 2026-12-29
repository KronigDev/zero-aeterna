//! Traders, the market, treasures and resources that come in by themselves.
use crate::fixed::{Fixed, Vec2};
use crate::kind::Amounts;
use crate::motion::{Aim, News, Outline};
use crate::obstacles::Id;
use crate::work::{BESIDE, Next, Order, SEARCH_RANGE, SECOND, Stage, Task};
use crate::world::{Event, World};
use serde::{Deserialize, Serialize};
use std::sync::Arc;

const DEAL: i32 = 100;
const BIG_DEAL: i32 = 500;
/// The market keeps a tenth.
const MARGIN: Fixed = Fixed::int(10);
/// Every hundred that change hands move the price by this much.
const PRICE_CHANGE: Fixed = Fixed::int(2);
const MOST_CHANGE: Fixed = Fixed::int(89);
const PRICE_RECOVERY: Fixed = Fixed::fraction(1, 2);
const RECOVERY_INTERVAL: u64 = 5 * SECOND;

/// What a trade between two markets brings: to the trader and, between different peoples, to the owners of both.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Gain {
    pub trader: i32,
    pub first: i32,
    pub second: i32,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Trade {
    /// One market while the route is being set up, then two.
    pub markets: Vec<Id>,
    /// Which one the trader goes to.
    pub heading: usize,
    /// Resource and gain that are under way.
    pub goods: Option<(u8, Gain)>,
    /// Places to pass before the next market, the last one is next.
    waypoints: Vec<Vec2>,
}

/// Gain for a distance, before all factors.
fn gain_for(square: f64, map: f64) -> f64 {
    square / (1.0 + 0.25 * square.sqrt() / map)
}

impl World {
    pub fn can_trade(&self, id: Id, target: Id) -> bool {
        let (Some(object), Some(place)) = (self.object(id), self.object(target)) else { return false };
        let Some(market) = place.kind.arms.market.as_ref().filter(|_| place.foundation.is_none() && object.kind.arms.trader.is_some()) else { return false };
        let is = |class: &str| self.kinds.words.find(class).is_some_and(|c| object.kind.is(c));
        (market.land && is("Organic") || market.naval && is("Ship")) && !self.is_enemy(object.owner, place.owner)
    }

    /// What one way between two markets would bring this trader.
    pub fn trade_gain(&self, id: Id, first: Id, second: Id) -> Option<Gain> {
        let object = self.object(id)?;
        let guests = object.garrison.iter().filter(|g| self.object(**g).is_some_and(|o| o.kind.arms.trader.is_some())).count();
        self.gain_between(object.kind.arms.trader?, guests, first, second)
    }

    /// What the traders from the first market would earn, for whoever has not trained any yet.
    pub fn future_gain(&mut self, first: Id, second: Id) -> Option<Gain> {
        let owner = self.object(first)?.owner;
        let trader = self.trains(first).into_iter().find_map(|name| self.kinds.of(&name, owner, &[]).ok()?.arms.trader)?;
        self.gain_between(trader, 0, first, second)
    }

    fn gain_between(&self, (factor, per_guest): (Fixed, Fixed), guests: usize, first: Id, second: Id) -> Option<Gain> {
        let (a, b) = (self.object(first)?, self.object(second)?);
        let (market_a, market_b) = (a.kind.arms.market.as_ref()?, b.kind.arms.market.as_ref()?);
        let way = self.place_in_world(first)? - self.place_in_world(second)?;
        // Plain square roots and divisions give the same result on every machine.
        let map = f64::from(self.ground.side());
        let number = |f: Fixed| f64::from(f.0) / 65536.0;
        let square = number(way.x).powi(2) + number(way.z).powi(2);
        let normal = (1024.0 / map).sqrt() / gain_for(10000.0, map);
        let base = (normal * number(factor) * gain_for(square, map)).round();
        let ship = 1.0 + number(per_guest) * guests as f64;
        let share = |bonus: Fixed| if a.owner == b.owner { 0 } else { ((base * number(bonus)).round() * ship).round() as i32 };
        Some(Gain { trader: (base * ship).round() as i32, first: share(market_a.foreign_bonus), second: share(market_b.foreign_bonus) })
    }

    /// Choose a market. After the second one the trader sets off.
    pub fn set_up_trade(&mut self, id: Id, target: Id, source: Option<Id>, route: Option<Arc<[Vec2]>>, queued: bool, front: bool) {
        if !self.can_trade(id, target) {
            self.order(id, Order { task: Task::WalkTo(target, BESIDE), forced: true }, queued, front);
            return;
        }
        let trade = &mut self.object_mut(id).unwrap().trade;
        if let Some(source) = source {
            trade.markets = vec![source];
        }
        if trade.markets.len() == 1 && trade.markets[0] == target {
            return;
        }
        if trade.markets.len() >= 2 {
            trade.markets.clear();
        }
        trade.markets.push(target);
        (trade.heading, trade.goods) = (0, None);
        trade.waypoints.clear();
        let (first, complete) = (trade.markets[0], trade.markets.len() == 2);
        let task = if complete { Task::Trade { target: first, route } } else { Task::WalkTo(first, BESIDE) };
        self.order(id, Order { task, forced: !complete }, queued, front);
    }

    /// Take back the choice of the first market.
    pub fn cancel_trade(&mut self, id: Id, target: Id) {
        if let Some(object) = self.object_mut(id) && object.trade.markets == [target] {
            object.trade = Trade::default();
        }
    }

    fn trade_range(&self, id: Id) -> Fixed {
        Fixed::ONE + self.body(id).map_or(Fixed::ZERO, |b| if let Outline::Round(r) = b.outline { r * 3 / 2 } else { Fixed::ZERO })
    }

    pub(crate) fn trade(&mut self, id: Id, target: Id, route: Option<Arc<[Vec2]>>, stage: Stage, news: Option<News>) -> Next {
        let range = self.trade_range(id);
        if !self.can_trade(id, target) {
            // The market is gone: go to the other one and wait there.
            let trade = &mut self.object_mut(id).unwrap().trade;
            trade.markets.retain(|m| *m != target);
            let other = trade.markets.first().copied();
            self.finish(id);
            if let Some(other) = other {
                self.order(id, Order { task: Task::WalkTo(other, BESIDE), forced: false }, false, true);
            }
            return Next::Again;
        }
        if stage != Stage::New {
            match news {
                Some(News::Arrived | News::Failed) => {}
                _ => return Next::Wait,
            }
            if self.object(id).unwrap().trade.waypoints.is_empty() {
                if news == Some(News::Failed) && !self.within(id, target, range) {
                    self.finish(id);
                    return Next::Again;
                }
                return self.exchange(id, target, route);
            }
            self.object_mut(id).unwrap().trade.waypoints.pop();
        }
        let next = self.object(id).unwrap().trade.waypoints.last().copied();
        self.go(id, next.map_or(Aim::Object(target), Aim::Place), range);
        self.stage(id, Stage::Going);
        Next::Wait
    }

    /// Unload at a market, load new goods and turn round.
    fn exchange(&mut self, id: Id, market: Id, route: Option<Arc<[Vec2]>>) -> Next {
        let object = self.object(id).unwrap();
        let (owner, markets) = (object.owner, object.trade.markets.clone());
        if markets.len() < 2 || markets.get(object.trade.heading) != Some(&market) {
            self.finish(id);
            return Next::Again;
        }
        let heading = (object.trade.heading + 1) % 2;
        let next = markets[heading];
        if let Some((resource, gain)) = object.trade.goods {
            let partners = [(owner, gain.trader), (self.object(market).map_or(owner, |o| o.owner), gain.first), (self.object(next).map_or(owner, |o| o.owner), gain.second)];
            for (player, amount) in partners.into_iter().filter(|p| p.1 > 0) {
                let mut amounts = [Fixed::ZERO; 4];
                amounts[resource as usize] = Fixed::int(amount);
                self.players[player as usize].receive(&amounts);
                self.players[player as usize].statistics.trade_income += Fixed::int(amount);
            }
            self.events.push(Event::Traded(id, market, resource, Fixed::int(gain.trader)));
        }
        let chance = self.random.whole(0, 99) as i32;
        let goods = self.players[owner as usize].trading_goods;
        let resource = goods.iter().scan(0, |sum, share| { *sum += i32::from(*share); Some(*sum) }).position(|sum| chance < sum).unwrap_or(3);
        let gain = self.trade_gain(id, market, next).filter(|g| g.trader > 0);
        let trade = &mut self.object_mut(id).unwrap().trade;
        trade.heading = heading;
        trade.goods = gain.map(|g| (resource as u8, g));
        trade.waypoints = route.as_ref().map(|r| r.to_vec()).unwrap_or_default();
        if heading == 1 {
            trade.waypoints.reverse();
        }
        if gain.is_none() {
            self.finish(id);
            return Next::Again;
        }
        let orders = &mut self.object_mut(id).unwrap().orders;
        orders.list[0].task = Task::Trade { target: next, route };
        orders.stage = Stage::New;
        Next::Again
    }

    // The market

    /// Prices of 100 of every resource when buying and selling.
    pub fn barter_prices(&self, player: u8) -> ([f64; 4], [f64; 4]) {
        let owner = &self.players[player as usize];
        let number = |f: Fixed| f64::from(f.0) / 65536.0;
        let price = |i: usize, margin: f64, factor: Fixed| (f64::from(DEAL) + margin + number(self.barter[i])) * number(factor);
        (std::array::from_fn(|i| price(i, number(MARGIN), owner.barter_buy[i])), std::array::from_fn(|i| price(i, -number(MARGIN), owner.barter_sell[i])))
    }

    pub fn can_barter(&self, player: u8) -> bool {
        self.kinds.words.find("Barter").is_some_and(|c| self.players[player as usize].number_of(c) > 0)
    }

    pub fn exchange_resources(&mut self, player: u8, sell: u8, buy: u8, amount: i32) {
        let (s, b) = (sell as usize, buy as usize);
        if s > 3 || b > 3 || s == b || amount != DEAL && amount != BIG_DEAL || !self.can_barter(player) {
            return;
        }
        let (buying, selling) = self.barter_prices(player);
        let owner = &mut self.players[player as usize];
        if owner.resources[s] < Fixed::int(amount) {
            self.events.push(Event::Message(player, "Insufficient resources."));
            return;
        }
        let got = Fixed::int((selling[s] / buying[b] * f64::from(amount)).round() as i32);
        owner.resources[s] -= Fixed::int(amount);
        owner.resources[b] += got;
        // Sold goods count as used; the summary takes them out again.
        owner.statistics.used[s] += Fixed::int(amount);
        owner.statistics.sold[s] += Fixed::int(amount);
        owner.statistics.bought[b] += got;
        self.events.push(Event::Bartered { player, sold: sell, bought: buy, given: Fixed::int(amount), got });
        let change = PRICE_CHANGE * got / DEAL;
        self.barter[s] = (self.barter[s] - change).max(-MOST_CHANGE).min(MOST_CHANGE);
        self.barter[b] = (self.barter[b] + change).max(-MOST_CHANGE).min(MOST_CHANGE);
    }

    /// Prices slowly go back to normal.
    pub(crate) fn update_barter(&mut self) {
        if self.time.is_multiple_of(RECOVERY_INTERVAL) {
            self.barter.iter_mut().for_each(|p| *p -= (*p).max(-PRICE_RECOVERY).min(PRICE_RECOVERY));
        }
    }

    // Income

    pub(crate) fn earn(&mut self, id: Id) {
        let time = self.time;
        let Some(object) = self.object_mut(id) else { return };
        let Some(trickle) = object.kind.arms.trickle.as_ref() else { return };
        if object.foundation.is_some() || trickle.rates == [Fixed::ZERO; 4] {
            // The time starts anew once there is something to earn.
            object.next_income = 0;
            return;
        }
        let (rates, interval) = (trickle.rates, u64::from(trickle.interval) * 1000);
        if object.next_income == 0 {
            object.next_income = time + interval;
        }
        let mut times = 0;
        while object.next_income <= time {
            object.next_income += interval;
            times += 1;
        }
        let owner = object.owner as usize;
        (0..times).for_each(|_| self.players[owner].receive(&rates));
    }

    pub(crate) fn pay_players(&mut self) {
        if self.time.is_multiple_of(SECOND) {
            for player in &mut self.players {
                let income = player.income;
                player.receive(&income);
            }
        }
    }

    pub fn tribute(&mut self, from: u8, to: u8, amounts: Amounts) {
        let active = |p: u8| self.players.get(p as usize).is_some_and(|p| p.state == crate::players::State::Active);
        let total = amounts.iter().fold(Fixed::ZERO, |sum, a| sum + *a);
        if from == to || !active(from) || !active(to) || amounts.iter().any(|a| *a < Fixed::ZERO) || total == Fixed::ZERO {
            return;
        }
        if !self.players[from as usize].can_pay(&amounts) {
            self.events.push(Event::Message(from, "Insufficient resources."));
            return;
        }
        let giver = &mut self.players[from as usize];
        giver.resources.iter_mut().zip(&amounts).for_each(|(have, a)| *have -= *a);
        giver.statistics.tributes_sent += total;
        let receiver = &mut self.players[to as usize];
        receiver.receive(&amounts);
        receiver.statistics.tributes_received += total;
        self.events.push(Event::Tribute { from, to, amounts });
    }

    // Treasures

    pub fn can_collect(&self, id: Id, target: Id) -> bool {
        self.object(id).is_some_and(|o| o.kind.arms.treasure_range.is_some()) && self.object(target).is_some_and(|t| t.kind.arms.treasure.is_some())
    }

    pub(crate) fn collect(&mut self, id: Id, target: Id, stage: Stage, news: Option<News>) -> Next {
        let range = self.object(id).and_then(|o| o.kind.arms.treasure_range).unwrap_or(Fixed::ZERO);
        if !self.can_collect(id, target) {
            return self.next_treasure(id, self.body(id).unwrap().position);
        }
        let close = self.within(id, target, range);
        match stage {
            Stage::Waiting(until) if close && until <= self.time => {
                let place = self.body(target).unwrap().position;
                let amounts = self.object(target).unwrap().kind.arms.treasure.as_ref().unwrap().0;
                let owner = self.object(id).unwrap().owner;
                self.players[owner as usize].receive(&amounts);
                self.players[owner as usize].statistics.treasures += 1;
                self.events.push(Event::Treasure(target, owner));
                self.remove(target);
                self.next_treasure(id, place)
            }
            Stage::Waiting(_) if close => Next::Wait,
            Stage::New | Stage::Going if close => {
                self.body_mut(id).unwrap().stop();
                self.face(id, target);
                let time = u64::from(self.object(target).unwrap().kind.arms.treasure.as_ref().unwrap().1) * 1000;
                self.stage(id, Stage::Waiting(self.time + time));
                Next::Wait
            }
            Stage::Going => {
                if news == Some(News::Failed) {
                    return self.next_treasure(id, self.body(target).unwrap().position);
                }
                Next::Wait
            }
            _ => {
                self.go(id, Aim::Object(target), range);
                self.stage(id, Stage::Going);
                Next::Wait
            }
        }
    }

    fn next_treasure(&mut self, id: Id, place: Vec2) -> Next {
        let old = match self.object(id).and_then(|o| o.orders.list.front()).map(|o| &o.task) {
            Some(Task::Treasure(old)) => *old,
            _ => 0,
        };
        if self.finish(id) {
            return Next::Again;
        }
        let owner = self.object(id).unwrap().owner;
        let found = self.near(place, SEARCH_RANGE, |o| o.id != old && o.kind.arms.treasure.is_some()).into_iter().find(|t| self.sees(owner, *t));
        if let Some(target) = found {
            self.order(id, Order { task: Task::Treasure(target), forced: true }, false, false);
        }
        Next::Again
    }

    pub(crate) fn collect_near(&mut self, id: Id, place: Vec2, stage: Stage, news: Option<News>) -> Next {
        match (stage, news) {
            (Stage::New, _) => {
                self.go(id, Aim::Place(place), Fixed::ZERO);
                self.stage(id, Stage::Going);
                Next::Wait
            }
            (_, Some(News::Arrived | News::Failed)) => self.next_treasure(id, place),
            _ => Next::Wait,
        }
    }

    // Bribes

    /// Pay somebody of another player to report what they see.
    pub fn bribe(&mut self, player: u8, target: u8) {
        if player == target || target as usize >= self.players.len() || !self.players[player as usize].researched.contains("unlock_spies") {
            return;
        }
        let candidates: Vec<Id> = self.objects.iter().flatten().filter(|o| o.owner == target && o.kind.arms.can_be_bribed && !o.spies.iter().any(|s| s.0 == player)).map(|o| o.id).collect();
        let Ok(spy) = self.kinds.of("special/spy", player, &[]) else { return };
        let node = self.kinds.node("special/spy");
        let value = |path: &str| node.as_ref().and_then(|n| n.get(path)).map_or(Fixed::ZERO, |n| Fixed(n.number()));
        let (duration, ratio) = (value("VisionSharing/Duration"), value("VisionSharing/FailureCostRatio"));
        let factor = self.players[target as usize].spy_price * if candidates.is_empty() { ratio } else { Fixed::ONE };
        let price = spy.cost.as_ref().map_or([Fixed::ZERO; 4], |c| c.resources.map(|r| Fixed::int((r * factor).floor())));
        if !self.players[player as usize].pay(&price) {
            self.events.push(Event::Message(player, "Insufficient resources."));
            return;
        }
        if candidates.is_empty() {
            self.players[player as usize].statistics.failed_bribes += 1;
            self.events.push(Event::Spied { player, target, unit: None });
            self.events.push(Event::Message(player, "There are no bribable units"));
            return;
        }
        let unit = candidates[self.random.whole(0, candidates.len() as u32 - 1) as usize];
        // Those who see far are caught sooner.
        let vision = self.object(unit).unwrap().kind.vision.max(Fixed::int(30));
        let ends = self.time + ((duration.mul_div(Fixed::int(60), vision).0 as u64 * SECOND) >> 16);
        self.object_mut(unit).unwrap().spies.push((player, ends));
        self.players[player as usize].statistics.bribes += 1;
        self.events.push(Event::Spied { player, target, unit: Some(unit) });
    }
}
