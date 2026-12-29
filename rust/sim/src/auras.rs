//! Auras: heroes, temples and wonders that change the values of others.
use crate::fixed::Fixed;
use crate::obstacles::Id;
use crate::players::State;
use crate::world::World;
use data::modifications::Reach;
use std::sync::Arc;

impl World {
    /// Whether an aura of `source` works for objects of `other`.
    fn reaches(&self, players: &[String], source: u8, other: u8) -> bool {
        if self.players[source as usize].state == State::Defeated || self.players[other as usize].state == State::Defeated {
            return false;
        }
        players.iter().any(|p| match p.as_str() {
            "Player" => source == other,
            "Ally" => self.is_ally(source, other),
            "ExclusiveAlly" => source != other && self.is_ally(source, other),
            "MutualAlly" => self.is_mutual_ally(source, other),
            "ExclusiveMutualAlly" => source != other && self.is_mutual_ally(source, other),
            "Enemy" => self.is_enemy(source, other),
            "Neutral" => self.is_neutral(source, other),
            _ => false,
        })
    }

    /// Find out who is influenced by which auras and give them new values if that has changed.
    pub(crate) fn update_auras(&mut self) {
        let count = self.players.len() as u8;
        let mut global: Vec<Vec<u16>> = vec![Vec::new(); count as usize];
        let mut on_player = global.clone();
        let mut on_object: Vec<(Id, u16)> = Vec::new();
        let from_objects = self.objects.iter().flatten().filter(|o| !o.kind.arms.auras.is_empty() && o.foundation.is_none()).flat_map(|o| o.kind.arms.auras.iter().map(move |a| (o.owner, o.id, a)));
        let from_players = (1..count).flat_map(|p| self.players[p as usize].own_auras.iter().map(move |a| (p, 0, a)));
        for (owner, id, name) in from_players.chain(from_objects) {
            let Some(number) = self.kinds.aura(name) else { continue };
            let rules = &self.kinds.auras[number as usize];
            let aura = &rules.aura;
            if aura.technology.as_ref().is_some_and(|t| !self.players[owner as usize].researched.contains(t)) {
                continue;
            }
            let add = |list: &mut Vec<u16>| {
                if aura.stackable || !list.contains(&number) {
                    list.push(number);
                }
            };
            match aura.reach {
                Reach::Global => (0..count).filter(|p| self.reaches(&aura.players, owner, *p)).for_each(|p| add(&mut global[p as usize])),
                Reach::Player => (0..count).filter(|p| self.reaches(&aura.players, owner, *p)).for_each(|p| add(&mut on_player[p as usize])),
                Reach::Range => {
                    let Some(place) = self.place_in_world(id) else { continue };
                    let affected: Vec<bool> = (0..count).map(|p| self.reaches(&aura.players, owner, p)).collect();
                    on_object.extend(self.near(place, Fixed::int(aura.radius), |o| o.id != id && affected[o.owner as usize] && rules.affects.matches(&o.kind.classes)).into_iter().map(|other| (other, number)));
                }
                Reach::Garrison => on_object.extend(self.object(id).and_then(|o| o.inside).map(|holder| (holder, number)).filter(|(h, _)| self.object(*h).is_some_and(|o| rules.affects.matches(&o.kind.classes)))),
                Reach::GarrisonedUnits | Reach::TurretedUnits => {
                    let Some(object) = self.object(id) else { continue };
                    let turret = aura.reach == Reach::TurretedUnits;
                    let units = object.garrison.iter().filter(|_| !turret).chain(object.turrets.iter().flatten().filter(|_| turret));
                    on_object.extend(units.filter(|u| self.object(**u).is_some_and(|o| rules.affects.matches(&o.kind.classes))).map(|u| (*u, number)));
                }
                Reach::Formation => on_object.extend(self.companions(id).into_iter().filter(|u| self.object(*u).is_some_and(|o| rules.affects.matches(&o.kind.classes))).map(|u| (u, number))),
                Reach::Nothing => {}
            }
        }

        for player in 0..count {
            let p = player as usize;
            global[p].sort_unstable();
            on_player[p].sort_unstable();
            if self.players[p].global_auras != global[p] || self.players[p].player_auras != on_player[p] {
                self.players[p].global_auras = std::mem::take(&mut global[p]);
                self.players[p].player_auras = std::mem::take(&mut on_player[p]);
                self.renew_player(player);
            }
        }
        on_object.sort_unstable();
        let mut rest = on_object.as_slice();
        for id in self.ids() {
            let mine = rest.iter().take_while(|(o, _)| *o == id).count();
            let (own, later) = rest.split_at(mine);
            rest = later;
            let mut list: Vec<u16> = own.iter().map(|(_, a)| *a).collect();
            let auras = &self.kinds.auras;
            list.dedup_by(|a, b| a == b && !auras[*a as usize].aura.stackable);
            if let Some(object) = self.object_mut(id) && object.auras != list {
                object.auras = list;
                self.renew(id);
            }
        }
    }

    /// Calculate all values of a player again, after research or a new global aura.
    pub(crate) fn renew_player(&mut self, player: u8) {
        let owner = &self.players[player as usize];
        self.kinds.set_modifiers(player, owner.researched.iter(), &owner.global_auras, owner.difficulty, owner.cheats.contains("fastactions"), &owner.house_rules);
        let (civ, auras, setting) = (owner.civ.clone(), owner.player_auras.clone(), owner.population_setting);
        let factor = self.kinds.player_value(&civ, player, &auras, "Player/MaxPopulation").map_or(Fixed::ONE, |d| Fixed(d.fixed()));
        self.players[player as usize].most_population = (factor * setting).round() + self.players[player as usize].extra_population;
        let mut value = |path: &str, normal: Fixed| self.kinds.player_value(&civ, player, &auras, path).map_or(normal, |d| Fixed(d.fixed()));
        let mut each = |path: &str, normal: Fixed| crate::kind::RESOURCES.map(|r| value(&format!("{path}/{r}"), normal));
        let (buy, sell, income) = (each("Player/BarterMultiplier/Buy", Fixed::ONE), each("Player/BarterMultiplier/Sell", Fixed::ONE), each("ResourceTrickle/Rates", Fixed::ZERO));
        let spy_price = value("Player/SpyCostMultiplier", Fixed::ONE);
        let own = &mut self.players[player as usize];
        (own.barter_buy, own.barter_sell, own.income, own.spy_price) = (buy, sell, income, spy_price);
        for id in self.ids() {
            if self.object(id).is_some_and(|o| o.owner == player) {
                self.renew(id);
            }
        }
    }

    /// Give an object the values that currently apply to it.
    pub(crate) fn renew(&mut self, id: Id) {
        let Some(object) = self.object(id).filter(|o| o.formation.is_none()) else { return };
        let (name, owner, auras) = (object.kind.name.clone(), object.owner, object.auras.clone());
        if let Ok(kind) = self.kinds.of(&name, owner, &auras) && !Arc::ptr_eq(&kind, &self.object(id).unwrap().kind) {
            self.change_kind(id, kind);
        }
    }
}
