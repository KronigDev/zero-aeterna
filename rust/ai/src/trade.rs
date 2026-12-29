//! Trade between markets and with the market itself.
use crate::builders::Obstacle;
use crate::classes::Class;
use crate::common::News;
use crate::computer::Computer;
use crate::config::Difficulty;
use crate::expansion::{MarketPlace, trade_gain};
use crate::game::{Activity, Game};
use crate::notes::{Role, Route};
use crate::plans::Wishes;
use crate::queues::QueueName;
use crate::regions::{Region, Sort};
use serde::{Deserialize, Serialize};
use sim::commands::Command;
use sim::world::Object;
use std::collections::BTreeSet;

const FOOD: usize = 0;

#[derive(Debug, Default, Serialize, Deserialize)]
pub struct Trade {
    /// Best route between finished markets, and best one if building sites count too.
    route: Option<Route>,
    possible: Option<Route>,
    /// A better place for a market may have become possible.
    pub looks_for_routes: bool,
    /// Routes that bring less are not worth it.
    pub least_gain: f64,
    traders: Option<i32>,
    /// Allies who know of a route to their markets.
    informed: BTreeSet<u8>,
}

/// Two markets with their places and regions.
struct Market<'a> {
    object: &'a Object,
    land: Region,
    sea: Option<Region>,
}

impl Computer {
    fn traders<'a>(&self, g: &Game<'a>) -> Vec<&'a Object> {
        g.my_units().filter(|u| self.notes[u.id].role == Some(Role::Trader)).collect()
    }

    pub fn update_trade(&mut self, g: &Game, news: &[&News]) {
        if self.hq.can_barter {
            self.barter(g);
        }
        if self.config.difficulty <= Difficulty::VeryEasy {
            return;
        }
        if self.has_market_news(g, news) {
            self.trade.looks_for_routes = true;
            self.builders.unblock(&g.name("structures/{civ}/market"));
            self.builders.unblock(&g.name("structures/{civ}/dock"));
            for trader in self.traders(g) {
                self.check_trader(g, trader);
            }
            self.check_routes(g, None);
        }
        if self.trade.route.is_some() {
            let traders = self.traders(g);
            for trader in &traders {
                self.update_trader(g, trader);
            }
            if self.played.is_multiple_of(5) {
                self.train_traders(g, &traders);
            }
            if self.played.is_multiple_of(20) && traders.len() >= 2 {
                self.research_trade(g);
            }
            if self.played.is_multiple_of(60) {
                self.choose_goods(g);
            }
        }
        if self.trade.looks_for_routes {
            self.look_for_market_place(g);
        }
    }

    /// Whether markets of the own people or of allies have appeared or disappeared, or friends have become enemies.
    fn has_market_news(&self, g: &Game, news: &[&News]) -> bool {
        let is_market = |id: u32| g.object(id).is_some_and(|o| o.foundation.is_none() && g.is(&o.kind, Class::Trade));
        news.iter().any(|item| match item {
            News::Gone(gone) => g.is_ally(gone.owner) && g.kind(&gone.kind).is_some_and(|kind| g.is(&kind, Class::Trade)),
            News::Created(id) | News::Finished(id) => is_market(*id) && g.object(*id).is_some_and(|o| g.is_ally(o.owner)),
            News::Owned { id, from, to } => is_market(*id) && (g.is_ally(*from) || g.is_ally(*to)),
            News::Diplomacy { .. } => true,
            _ => false,
        })
    }

    fn train_traders(&mut self, g: &Game, traders: &[&Object]) {
        let Some(route) = self.trade.route.filter(|_| self.queues[QueueName::Trader].is_empty()) else { return };
        let ships = traders.iter().filter(|t| g.is(&t.kind, Class::Ship)).count() as i32;
        let trained = |at_sea: bool| self.trainings.iter().filter(|t| t.wishes.role == Some(Role::Trader) && t.wishes.sea.is_some() == at_sea).map(|t| t.count).sum::<i32>();
        let (at_sea, on_land) = (ships + trained(true), traders.len() as i32 - ships + trained(false));
        let wanted = self.trade.traders.unwrap_or(self.config.traders);
        if at_sea + on_land >= wanted && if route.sea.is_some() { at_sea } else { on_land } >= wanted / 2 {
            return;
        }
        let mut wishes = Wishes { role: Some(Role::Trader), ..Wishes::default() };
        let name = if let Some(sea) = route.sea {
            // Merchant ships that were built to carry people at the beginning can now do what they are made for.
            let merchants: Vec<&Object> = self.transports_on(g, sea).into_iter().filter(|s| g.is(&s.kind, Class::Trader)).collect();
            if merchants.iter().any(|s| self.notes[s.id].role == Some(Role::SwitchToTrader)) {
                return;
            }
            if let Some(ship) = merchants.last() {
                let note = self.notes.edit(ship.id);
                note.role = Some(if note.transports.is_none() { Role::Trader } else { Role::SwitchToTrader });
                return;
            }
            wishes.sea = Some(sea);
            "units/{civ}/ship_merchant"
        } else {
            let is_naval = g.object(route.source).is_some_and(|o| g.is(&o.kind, Class::Naval));
            wishes.base = self.notes[if is_naval { route.target } else { route.source }].base;
            "units/{civ}/support_trader"
        };
        let plan = self.unit_plan(g, &g.name(name), wishes, 1, 1);
        self.queues[QueueName::Trader].add(plan);
    }

    fn update_trader(&mut self, g: &Game, trader: &Object) {
        let is_ship = g.is(&trader.kind, Class::Ship);
        if is_ship && self.played.is_multiple_of(5) && g.activity(trader) != Activity::Collecting && self.collect_treasure(g, trader) {
            return;
        }
        let Some(place) = g.at(trader).filter(|_| self.trade.route.is_some() && g.is_idle(trader) && self.notes[trader.id].journey.is_none()) else { return };
        let region = if is_ship { g.sea_of(trader) } else { g.land_of(trader) };
        let Some(route) = self.check_routes(g, Some(region)) else { return };
        let (Some(source), Some(target)) = (g.place_of(route.source), g.place_of(route.target)) else { return };
        let is_source_nearer = target.square(place) >= source.square(place);
        if !is_ship && route.land != Some(region) {
            if let Some(land) = route.land {
                self.require_transport(g, trader, region, land, if is_source_nearer { source } else { target });
            }
            return;
        }
        if is_source_nearer {
            self.trade(trader.id, route.target, route.source);
        } else {
            self.trade(trader.id, route.source, route.target);
        }
        self.notes.edit(trader.id).route = Some(route);
    }

    /// Whether a trader has to look for another route after the markets have changed.
    fn check_trader(&mut self, g: &Game, trader: &Object) {
        let Some(present) = self.notes[trader.id].route else { return };
        if g.at(trader).is_none() {
            self.notes.edit(trader.id).route = None;
            return;
        }
        let is_ship = g.is(&trader.kind, Class::Ship);
        let best = self.check_routes(g, Some(if is_ship { g.sea_of(trader) } else { g.land_of(trader) }));
        let ends = [present.source, present.target];
        if best.is_some_and(|b| ends.contains(&b.source) && ends.contains(&b.target)) {
            return;
        }
        self.notes.edit(trader.id).route = None;
        if best.is_none() && !is_ship && let Some(place) = self.nearest_town(g, trader).and_then(|town| g.at(town)) {
            self.walk_near(g, trader.id, place, 0.0, 15.0);
            return;
        }
        self.stop(trader.id);
    }

    /// What is bought by trading: a bit of everything that is running out, and most of all what is needed now.
    fn choose_goods(&mut self, g: &Game) {
        let (stocks, needs, rates) = (self.resource_levels(g, 2), self.needs(g), self.wanted_rates(g));
        let mut goods = [0u8; 4];
        let mut traders = f64::from(self.config.traders);
        for r in 1..4 {
            let is_wanted = rates[r] > 0.0;
            let (share, more) = match stocks[r] {
                s if s < 200.0 => (if is_wanted { 20 } else { 10 }, (3.0 + (rates[r] / 30.0).ceil()).min(5.0)),
                s if s < 500.0 => (if is_wanted { 15 } else { 10 }, 2.0),
                s if s < 1000.0 => (10, 1.0),
                _ => (0, 0.0),
            };
            goods[r] = share;
            traders += more;
        }
        self.trade.traders = Some((self.config.scale * traders).round() as i32);
        let Some(first) = needs.first() else { return };
        let left = 100 - goods.iter().sum::<u8>();
        let main = (u32::from(left) * 70 / 100) as u8;
        goods[first.resource] += main;
        goods[needs.get(1).filter(|n| n.wanted > 0.0).unwrap_or(first).resource] += left - main;
        self.orders.push(Command::TradingGoods(goods));
    }

    /// Exchange something that is not needed for something that is missing. Once at a time, because prices change.
    fn barter(&mut self, g: &Game) {
        let (available, needs, rates) = (self.available(g), self.current_needs(g), self.current_rates(g));
        let (buying, selling) = g.world.barter_prices(g.me);
        let rate = |buy: usize, sell: usize| (100.0 * selling[sell] / buying[buy]).round();
        for buy in 0..4 {
            if needs[buy] == 0.0 || needs[buy] < rates[buy] * 30.0 {
                continue;
            }
            let mut best: Option<(f64, usize)> = None;
            for sell in (0..4).filter(|sell| *sell != buy && needs[*sell] <= 0.0 && available[*sell] >= 500.0) {
                let least = least_rate(buy, sell, available[sell]);
                if rate(buy, sell) > best.map_or(0.0, |(rate, _)| rate).max(least) {
                    best = Some((rate(buy, sell), sell));
                }
            }
            if let Some((_, sell)) = best {
                self.orders.push(Command::Barter { sell: sell as u8, buy: buy as u8, amount: if available[sell] > 5000.0 { 500 } else { 100 } });
                return;
            }
        }
        // Too much food can always be exchanged for something that runs out.
        if available[FOOD] < 1000.0 || needs[FOOD] > 0.0 {
            return;
        }
        let mut best: Option<(f64, usize)> = None;
        for buy in 1..4 {
            let mut least = 80.0;
            if available[buy] < 5000.0 && available[FOOD] > 5000.0 {
                least -= 20.0 - (available[buy] / 250.0).floor();
            }
            let choice = rate(buy, FOOD) / (100.0 + available[buy]);
            if rate(buy, FOOD) >= least && choice > best.map_or(0.0, |(choice, _)| choice) {
                best = Some((choice, buy));
            }
        }
        if let Some((_, buy)) = best {
            self.orders.push(Command::Barter { sell: FOOD as u8, buy: buy as u8, amount: if available[FOOD] > 5000.0 { 500 } else { 100 } });
        }
    }

    /// Find the best routes, and return the best one for somebody in a region.
    pub fn check_routes(&mut self, g: &Game, region: Option<Region>) -> Option<Route> {
        (self.trade.route, self.trade.possible) = (None, None);
        let markets = |player: u8| g.structures_of(player).filter(|o| g.is(&o.kind, Class::Trade) && g.at(o).is_some());
        let describe = |object| Market { object, land: g.land_of(object), sea: g.is(&object.kind, Class::Naval).then(|| g.sea_of(object)) };
        let own: Vec<Market> = markets(g.me).map(describe).collect();
        let foreign: Vec<Market> = g.players().filter(|p| g.is_exclusive_ally(*p)).flat_map(markets).map(describe).collect();
        if own.len() + foreign.len() < 2 {
            return None;
        }
        let only_own = foreign.is_empty();
        let others = if only_own { &own } else { &foreign };
        let factors = [self.trade_factor(g, false), self.trade_factor(g, true)];
        let sort = region.map(|r| g.common.regions.sort(r));
        let (mut route, mut possible, mut here, mut on_land): (Option<Route>, Option<Route>, Option<Route>, Option<Route>) = (None, None, None, None);
        let is_better = |best: &Option<Route>, gain: f64| best.is_none_or(|b| gain >= b.gain);
        for source in &own {
            for target in others.iter().filter(|m| !only_own || source.object.id < m.object.id) {
                let Some(found) = self.route_between(g, source, target, factors) else { continue };
                if source.object.foundation.is_none() && target.object.foundation.is_none() {
                    let is_here = sort == Some(Sort::Water) && found.sea == region || sort == Some(Sort::Land) && found.land == region;
                    if is_here && is_better(&here, found.gain) {
                        here = Some(found);
                    } else if !is_here && sort == Some(Sort::Land) && is_better(&on_land, found.gain) {
                        on_land = Some(found);
                    }
                    if is_better(&route, found.gain) {
                        route = Some(found);
                    }
                }
                if is_better(&possible, found.gain) {
                    possible = Some(found);
                }
            }
        }
        (self.trade.route, self.trade.possible) = (route, possible);
        let owners = [route?.source, route?.target].map(|id| g.object(id).map_or(g.me, |o| o.owner));
        if let Some(ally) = owners.into_iter().find(|owner| *owner != g.me) && self.trade.informed.insert(ally) {
            self.announce_trade_route(ally);
        }
        here.or(on_land)
    }

    /// What traders can earn between two markets, if there is a way.
    fn route_between(&self, g: &Game, source: &Market, target: &Market, factors: [Option<f64>; 2]) -> Option<Route> {
        let land = (source.land == target.land).then_some(source.land);
        let sea = source.sea.filter(|sea| target.sea == Some(*sea));
        let (from, to) = (g.at(source.object)?, g.at(target.object)?);
        if land.is_none() && sea.is_none() || land.is_some() && g.crosses_enemy_land(from, to) {
            return None;
        }
        let factor = factors[0].filter(|_| land.is_some()).or(factors[1].filter(|_| sea.is_some()))?;
        let gain = (factor * trade_gain(from.square(to), f64::from(g.world.ground.side()))).round();
        (gain >= self.trade.least_gain).then_some(Route { source: source.object.id, target: target.object.id, gain, land, sea })
    }

    /// Build another market if a much better route becomes possible with it.
    fn look_for_market_place(&mut self, g: &Game) {
        let name = "structures/{civ}/market";
        let is_market = |name: &str| g.kind(name).is_some_and(|kind| g.is(&kind, Class::Trade));
        let is_planned = [QueueName::EconomicBuilding, QueueName::Dock].into_iter().any(|queue| self.queues[queue].plans.iter().any(|p| is_market(&p.name)));
        let has_any = || g.players().filter(|p| g.is_ally(*p)).any(|p| g.structures_of(p).any(|o| g.is(&o.kind, Class::Trade)));
        if is_planned || !self.can_build(g, name) || !has_any() {
            return;
        }
        let Some(kind) = g.kind(&g.name(name)) else { return };
        self.check_routes(g, None);
        let Some(MarketPlace::Best { gain, .. }) = self.best_market(g, &kind) else {
            if g.have(Class::Market) {
                self.builders.block(g, &kind.name, 90.0, Obstacle::Room);
            } else {
                self.trade.looks_for_routes = false;
            }
            return;
        };
        self.trade.looks_for_routes = false;
        if !self.is_new_market_worth(gain) {
            return;
        }
        let queue = QueueName::EconomicBuilding;
        let is_first = self.trade.route.is_none();
        if is_first {
            self.queues.change_priority(queue, 2.0 * self.config.priority(queue));
        }
        let plan = self.building_plan(g, name, Wishes::default(), None);
        self.queues[queue].add(plan.map(|p| if is_first { p.resetting(queue) } else { p }));
    }

    pub fn is_new_market_worth(&self, gain: f64) -> bool {
        gain >= self.trade.least_gain && self.trade.possible.is_none_or(|route| gain >= 2.0 * route.gain || gain >= route.gain + 20.0)
    }
}

/// The least that has to be paid for 100 of a resource. The more there is of it, the cheaper it may be sold.
fn least_rate(buy: usize, sell: usize, available: f64) -> f64 {
    if sell == FOOD {
        return match available {
            a if a > 40_000.0 => 0.0,
            a if a > 15_000.0 => 5.0,
            a if a > 1000.0 => 10.0,
            _ => 30.0,
        };
    }
    let least = match available {
        a if a > 5000.0 => 30.0,
        a if a > 1000.0 => 50.0,
        _ => 70.0,
    };
    if buy == FOOD { least + 20.0 } else { least }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::bases::Source;
    use std::cell::RefCell;

    #[test]
    fn stocks_far_away_do_not_help_traders() {
        let (world, common, mut computer, ids) = crate::tests::town(&[("gaia/tree/oak_large", 0, 60); 9]);
        let library = RefCell::default();
        let game = Game::new(&world, &common, &library, 1);
        let mut wood = |distance: usize| {
            let sources = &mut computer.bases.list[1].sources[1];
            sources.iter_mut().for_each(Vec::clear);
            sources[distance] = ids.iter().map(|&id| Source { dropsite: 0, id, square: 0.0 }).collect();
            computer.choose_goods(&game);
            computer.trade.traders
        };
        assert!(wood(1) < wood(2));
    }
}
