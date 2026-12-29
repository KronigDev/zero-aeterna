//! Whom and what to attack, and what is in the way.
use crate::attack::{Attack, AttackKind};
use crate::classes::Class;
use crate::computer::Computer;
use crate::facts::is_siege;
use crate::game::{Game, has_arrows, obstruction_radius, progress};
use crate::place::Place;
use crate::regions::Region;
use sim::ground::Use;
use sim::kind::Passability;
use sim::obstacles::crosses;
use sim::path::{Goal, find};
use sim::rules::Victory;
use sim::world::{GAIA, Object};
use std::collections::BTreeSet;

/// How much room a way needs.
#[derive(Clone, Copy)]
pub enum Way {
    Narrow,
    /// For siege engines.
    Wide,
}

/// Towers this close protect a building.
const PROTECTED: f64 = 80.0 * 80.0;

impl Computer {
    /// Corners of the way to a place, the last one first.
    pub fn way(&self, g: &Game, from: Place, to: Place, way: Way) -> Vec<Place> {
        let passability = match way {
            Way::Narrow => Passability::Default,
            Way::Wide => Passability::Large,
        };
        find(g.world.ground.layer(Use::Walk(passability)), from.exact(), &Goal::Point(to.exact())).into_iter().map(Place::from).collect()
    }

    // Enemies

    fn foes(&self, g: &Game) -> Vec<u8> {
        g.players().filter(|p| g.is_enemy(*p) && g.is_active(*p)).collect()
    }

    /// The player who should be attacked. The first choice of an attack also counts for later ones.
    pub fn choose_enemy(&mut self, g: &Game, attack: &Attack) -> Option<u8> {
        let mut enemy = if g.has_victory(Victory::Wonder) { owner_of_best_wonder(g) } else { None };
        if g.has_victory(Victory::CaptureTheRelic) && (enemy.is_none() || self.dice.chance(0.5)) {
            enemy = self.owner_of_most_relics(g).or(enemy);
        }
        if enemy == Some(GAIA) {
            self.wait_for_next_relic(g);
        }
        if enemy.is_none() {
            if attack.enemy.is_none() && attack.kind != AttackKind::Huge && let Some(last) = self.attacks.enemy && self.foes(g).contains(&last) && count_all(g, last) > 0 {
                return Some(last);
            }
            enemy = self.closest_or_strongest_enemy(g, attack.kind);
        }
        if attack.enemy.is_none() {
            self.attacks.enemy = enemy;
        }
        enemy
    }

    fn owner_of_most_relics(&self, g: &Game) -> Option<u8> {
        let mut candidates = self.foes(g);
        if self.victory.may_capture_relics() {
            candidates.insert(0, GAIA);
        }
        let count = |player: u8| g.objects(&g.common.relics).filter(|o| o.owner == player).count();
        let mut most = 0;
        let mut owner = None;
        for player in candidates {
            if count(player) > most {
                (most, owner) = (count(player), Some(player));
            }
        }
        owner
    }

    fn closest_or_strongest_enemy(&self, g: &Game, kind: AttackKind) -> Option<u8> {
        let mut foes = self.foes(g);
        if kind == AttackKind::Rush {
            // Some peoples are too well defended from the start.
            let is_defense = |o: &&Object| g.is_any(&o.kind, &[Class::Tower, Class::WallTower, Class::Fortress]);
            foes.retain(|p| g.structures_of(*p).filter(is_defense).count() <= 6);
        }
        if kind != AttackKind::Huge {
            let mut near: Option<(f64, u8)> = None;
            let centers: Vec<(Place, Region, u8)> = g.centers().filter_map(|o| Some((g.at(o)?, g.land_of(o), o.owner))).collect();
            for (own, land, _) in centers.iter().filter(|(_, _, owner)| *owner == g.me) {
                for (place, _, owner) in centers.iter().filter(|(_, l, owner)| l == land && foes.contains(owner)) {
                    let distance = own.square(*place);
                    if near.is_none_or(|(least, _)| distance <= least) {
                        near = Some((distance, *owner));
                    }
                }
            }
            if let Some((_, owner)) = near {
                return Some(owner);
            }
        }
        let has_center = |player: u8| g.structures_of(player).any(|o| g.is(&o.kind, Class::CivCentre));
        let strength = |player: u8| count_all(g, player) + if has_center(player) { 500 } else { 0 };
        foes.into_iter().map(|p| (strength(p), p)).filter(|(count, _)| *count > 0).max().map(|(_, p)| p)
    }

    // Targets

    pub fn choose_target(&mut self, g: &Game, attack: &mut Attack) -> bool {
        if attack.enemy.is_none() {
            attack.enemy = self.choose_enemy(g, attack);
            if attack.enemy.is_none() {
                return false;
            }
        }
        let mut target = self.nearest_target(g, attack, attack.rally, None);
        if target.is_none() && attack.only_target.is_none() {
            // Maybe nothing is left of the previous enemy.
            attack.enemy = self.choose_enemy(g, attack);
            if attack.enemy.is_some() {
                target = self.nearest_target(g, attack, attack.rally, None);
            }
        }
        let Some((target, place)) = target.and_then(|t| Some((t, g.at(t)?))) else {
            attack.target = None;
            return false;
        };
        (attack.target, attack.target_place) = (Some(target.id), place);
        self.move_rally(g, attack, g.land_of(target))
    }

    /// The best target close to a place, only on this land if there is one. If walls are in the way, they are the target.
    pub fn nearest_target<'a>(&mut self, g: &Game<'a>, attack: &mut Attack, from: Place, land: Option<Region>) -> Option<&'a Object> {
        attack.is_blocked = false;
        let targets: Vec<&Object> = if let Some(only) = attack.only_target {
            g.object(only).into_iter().collect()
        } else {
            match attack.kind {
                AttackKind::Raid => self.defense.targets.iter().filter_map(|id| g.object(*id)).collect(),
                AttackKind::Huge => vital_targets(g, attack.enemy, land),
                AttackKind::Rush | AttackKind::Normal => {
                    let easy = self.unprotected_target(g, attack, land);
                    let is_strong = || attack.is_forced || self.attackers(g, attack.id).iter().any(|u| is_siege(&g.common.classes, &u.kind));
                    if easy.is_none() && is_strong() { vital_targets(g, attack.enemy, land) } else { easy.into_iter().collect() }
                }
            }
        };
        let looks_for_relics = attack.enemy == Some(GAIA) && g.has_victory(Victory::CaptureTheRelic);
        let mut near: Option<(f64, &Object)> = None;
        for target in targets {
            if looks_for_relics && (!g.is(&target.kind, Class::Relic) || self.victory.is_relic_wanted(target.id)) || !is_valid(g, target, land) {
                continue;
            }
            let Some(place) = g.at(target) else { continue };
            let is_poor = matches!(attack.kind, AttackKind::Normal | AttackKind::Huge) && g.is(&target.kind, Class::Field);
            let distance = place.square(from) + if is_poor { 100_000.0 } else { 0.0 };
            if near.is_none_or(|(least, _)| distance < least) {
                near = Some((distance, target));
            }
        }
        let target = self.check_way(g, attack, near?.1, from)?;
        if looks_for_relics && g.is(&target.kind, Class::Relic) {
            self.victory.want_relic(target.id, attack.id);
        }
        attack.enemy = Some(target.owner);
        Some(target)
    }

    /// A building that no tower protects, as close as possible.
    fn unprotected_target<'a>(&self, g: &Game<'a>, attack: &Attack, land: Option<Region>) -> Option<&'a Object> {
        let units = self.attackers(g, attack.id);
        let from = crate::army::middle_of(units.iter().filter_map(|u| g.at(u))).unwrap_or(attack.rally);
        let look = |owner: Option<u8>| {
            let buildings: Vec<(&Object, Place)> = enemy_structures(g, owner).filter(|o| o.owner != GAIA).filter_map(|o| Some((o, g.at(o)?))).collect();
            let armed: Vec<Place> = buildings.iter().filter(|(o, _)| has_arrows(&o.kind)).map(|(_, place)| *place).collect();
            let is_easy = |o: &Object, place: Place| !has_arrows(&o.kind) && is_valid(g, o, land) && !armed.iter().any(|a| a.square(place) < PROTECTED);
            let easy = buildings.into_iter().filter(|(o, place)| is_easy(o, *place)).map(|(o, place)| (place.square(from), o));
            easy.min_by(|a, b| a.0.total_cmp(&b.0)).map(|(_, o)| o)
        };
        look(attack.enemy).or_else(|| if attack.kind == AttackKind::Rush { look(None) } else { None })
    }

    /// Whether the target can be reached. If a wall or gate is in the way, that becomes the target.
    fn check_way<'a>(&self, g: &Game<'a>, attack: &mut Attack, target: &'a Object, from: Place) -> Option<&'a Object> {
        if g.land_of(target) != g.common.regions.land_at(from) {
            return Some(target);
        }
        let to = g.at(target)?;
        let way = self.way(g, from, to, Way::Narrow);
        let end = *way.first()?;
        let is_there = end.distance(to) < obstruction_radius(&target.kind).1 + 10.0;
        let blocker = obstacle_ahead(g, end, to, is_there).or_else(|| gate_on_way(g, &way));
        attack.is_blocked = blocker.is_some();
        blocker.or(Some(target))
    }

    /// Make sure that a started attack has a target. Returns false if there is nothing left to do.
    pub fn renew_target(&mut self, g: &Game, attack: &mut Attack, place: Place) -> bool {
        let mut target = attack.target.and_then(|id| g.object(id));
        if let Some(unit) = target.filter(|o| g.is(&o.kind, Class::Unit) && o.inside.is_some()) {
            // Heroes hide in buildings.
            target = unit.inside.and_then(|holder| g.object(holder)).filter(|holder| g.is_enemy(holder.owner));
        }
        if attack.enemy.is_none_or(|enemy| !g.is_enemy(enemy)) {
            attack.enemy = self.choose_enemy(g, attack);
            if attack.enemy.is_none() {
                return false;
            }
            target = target.filter(|o| Some(o.owner) == attack.enemy);
        }
        // Whatever belongs to nobody now was given up.
        target = target.filter(|o| o.owner != GAIA || attack.enemy == Some(GAIA));
        if target.is_none() {
            let units = self.attackers(g, attack.id);
            let land = self.land_of_attack(g, &units, place);
            target = self.nearest_target(g, attack, place, land);
            if target.is_none() {
                if attack.only_target.is_some() {
                    return false;
                }
                if let Some((enemy, other)) = self.target_of_other_attack(g, land) {
                    (attack.enemy, target) = (Some(enemy), Some(other));
                } else {
                    attack.enemy = self.choose_enemy(g, attack);
                    target = if attack.enemy.is_some() { self.nearest_target(g, attack, place, land) } else { None };
                }
            }
        }
        attack.target = target.map(|o| o.id);
        let Some(place) = target.and_then(|o| g.at(o)) else { return false };
        attack.target_place = place;
        true
    }

    /// What another attack on the same land is about, to help it.
    fn target_of_other_attack<'a>(&self, g: &Game<'a>, land: Option<Region>) -> Option<(u8, &'a Object)> {
        self.attacks.started().find_map(|other| {
            let (target, enemy) = (g.object(other.target?)?, other.enemy?);
            let is_useful = g.is_enemy(target.owner) && g.is_enemy(enemy) && Some(g.land_of(target)) == land && (target.owner != GAIA || enemy == GAIA) && g.at(target).is_some();
            is_useful.then_some((enemy, target))
        })
    }
}

fn count_all(g: &Game, player: u8) -> usize {
    g.common.units[player as usize].len() + g.common.structures[player as usize].len()
}

/// Buildings of one enemy or of all.
pub fn enemy_structures<'a>(g: &Game<'a>, owner: Option<u8>) -> impl Iterator<Item = &'a Object> + use<'a> {
    let owners: Vec<u8> = owner.map_or_else(|| (0..g.world.players.len() as u8).filter(|p| g.is_enemy(*p)).collect(), |p| vec![p]);
    let (world, common) = (g.world, g.common);
    owners.into_iter().flat_map(move |p| &common.structures[p as usize]).filter_map(|id| world.object(*id))
}

/// A finished wonder or the one that is closest to being finished.
fn owner_of_best_wonder(g: &Game) -> Option<u8> {
    let wonders = enemy_structures(g, None).filter(|o| o.owner != GAIA && g.is(&o.kind, Class::Wonder));
    let mut best: Option<(f64, u8)> = None;
    for wonder in wonders {
        let Some(progress) = progress(wonder) else { return Some(wonder.owner) };
        if best.is_none_or(|(most, _)| progress >= most) {
            best = Some((progress, wonder.owner));
        }
    }
    best.map(|(_, owner)| owner)
}

/// Buildings that will soon belong to somebody else anyway are pointless, unless they are dangerous.
fn is_valid(g: &Game, target: &Object, land: Option<Region>) -> bool {
    let is_dangerous = || target.kind.arms.arrows.as_ref().is_some_and(|a| a.default > 0) || !target.garrison.is_empty();
    g.at(target).is_some() && land.is_none_or(|land| g.land_of(target) == land) && (!g.is_decaying(target) || is_dangerous())
}

/// What an enemy cannot do without.
fn vital_targets<'a>(g: &Game<'a>, enemy: Option<u8>, land: Option<Region>) -> Vec<&'a Object> {
    let mut targets: Vec<&Object> = Vec::new();
    let is_theirs = |o: &&Object| enemy.map_or_else(|| g.is_enemy(o.owner), |enemy| o.owner == enemy);
    let units = || (0..g.world.players.len() as u8).filter(|p| enemy.map_or_else(|| g.is_enemy(*p), |enemy| *p == enemy)).flat_map(|p| g.units_of(p));
    if g.has_victory(Victory::Wonder) {
        targets.extend(enemy_structures(g, enemy).filter(|o| g.is(&o.kind, Class::Wonder)));
    }
    if g.has_victory(Victory::Regicide) {
        targets.extend(units().filter(|o| g.is(&o.kind, Class::Hero)));
    }
    if g.has_victory(Victory::CaptureTheRelic) {
        targets.extend(g.objects(&g.common.relics).filter(is_theirs));
    }
    targets.retain(|o| is_valid(g, o, land));
    if !targets.is_empty() {
        return targets;
    }
    let buildings: Vec<&Object> = enemy_structures(g, enemy).filter(|o| is_valid(g, o, land)).collect();
    for class in [Class::CivCentre, Class::ConquestCritical, Class::Town, Class::Village] {
        let found: Vec<&Object> = buildings.iter().copied().filter(|o| g.is(&o.kind, class)).collect();
        if !found.is_empty() {
            return found;
        }
    }
    units().filter(|o| g.is(&o.kind, Class::ConquestCritical) && !g.is(&o.kind, Class::Ship)).collect()
}

/// An enemy building right in front of the end of a way. If the target is already close, only gates matter.
fn obstacle_ahead<'a>(g: &Game<'a>, end: Place, to: Place, is_there: bool) -> Option<&'a Object> {
    let share = 1.8 / end.distance(to).max(0.1);
    let ahead = Place::new(end.x + (to.x - end.x) * share, end.z + (to.z - end.z) * share).exact();
    let (x, z) = (ahead.x.floor(), ahead.z.floor());
    let blocks = |o: &&Object| g.is_enemy(o.owner) && g.is(&o.kind, Class::Structure) && !g.is(&o.kind, Class::Field) && (!is_there || g.is(&o.kind, Class::Gate));
    let hit = g.world.obstacles.around((x, z, x + 1, z + 1)).filter(|s| s.obstacle.rect.distance_square(ahead) == 0).map(|s| s.id).collect::<BTreeSet<_>>();
    hit.into_iter().filter_map(|id| g.object(id)).find(blocks)
}

/// The first enemy gate that a way leads through. Gates let only friends pass.
fn gate_on_way<'a>(g: &Game<'a>, way: &[Place]) -> Option<&'a Object> {
    let gates: Vec<&Object> = enemy_structures(g, None).filter(|o| g.is(&o.kind, Class::Gate)).collect();
    if gates.is_empty() {
        return None;
    }
    way.windows(2).rev().find_map(|step| {
        let (a, b) = (step[1].exact(), step[0].exact());
        let area = sim::obstacles::bounds(a, b, sim::fixed::Fixed::ONE);
        let crossed: BTreeSet<_> = g.world.obstacles.around(area).filter(|s| crosses(s.obstacle.rect.local(a), s.obstacle.rect.local(b), s.obstacle.rect.half)).map(|s| s.id).collect();
        gates.iter().copied().find(|gate| crossed.contains(&gate.id))
    })
}
