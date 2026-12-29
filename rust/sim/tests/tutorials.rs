//! Both tutorials played from the first lesson to the last one.
mod common;
use common::*;
use data::map::Map;
use sim::commands::{Command, Duty, Errand};
use sim::fixed::{Fixed, Vec2};
use sim::obstacles::Id;
use sim::players::State;
use sim::scripts::Script;
use sim::scripts::tutorial::Tutorial;
use sim::setup::{Settings, start};
use sim::town::Rally;
use sim::world::{Event, World};
use std::path::Path;

struct Lesson {
    world: World,
    civ: &'static str,
}

impl Lesson {
    fn new(map: &str, civ: &'static str) -> Self {
        let data = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data");
        let map = Map::load(&data.join("maps/tutorials").join(map)).unwrap();
        let settings = Settings::read(&map.settings).unwrap();
        let mut game = start(&data.join("simulation"), &map, &settings).unwrap().world;
        game.players[1].resources = [Fixed::int(20000).into(); 4];
        let mut lesson = Self { world: game, civ };
        lesson.wait(1);
        lesson
    }

    fn tutorial(&self) -> &Tutorial {
        match &self.world.scripts.running[0] {
            Script::Tutorial(tutorial) => tutorial,
            #[allow(unreachable_patterns)]
            _ => panic!("no tutorial"),
        }
    }

    /// Number of the lesson on show, counted from one.
    fn number(&self) -> usize {
        self.tutorial().texts().len()
    }

    fn order(&mut self, command: Command) {
        self.world.events.clear();
        self.world.command(1, &command);
        self.world.step();
    }

    fn wait(&mut self, turns: usize) {
        for _ in 0..turns {
            self.world.events.clear();
            self.world.step();
        }
    }

    fn until(&mut self, number: usize, most: usize) {
        for _ in 0..most * 5 {
            if self.number() >= number {
                break;
            }
            self.wait(1);
        }
        self.expect(number);
    }

    fn expect(&self, number: usize) {
        assert_eq!(self.number(), number, "at “{}”, warning {:?}", self.tutorial().texts().last().unwrap()[0].0, self.tutorial().warning());
    }

    fn ready(&mut self) {
        assert!(self.tutorial().asks, "lesson {} does not ask", self.number());
        let before = self.number();
        self.order(Command::Ready);
        self.expect(before + 1);
    }

    fn own(&self, class: &str) -> Vec<Id> {
        self.world.of_player(1, class)
    }

    fn one(&self, class: &str) -> Id {
        *self.own(class).first().unwrap_or_else(|| panic!("no {class}"))
    }

    /// The nearest resource of a sort to the centre.
    fn stock(&self, sort: &str) -> Id {
        let centre = self.one("CivilCentre");
        let all = self.world.ids().filter(|id| self.world.stock_of(*id).is_some_and(|s| s.1 == sort) && self.world.body(*id).is_some());
        all.min_by(|a, b| far(&self.world, *a, centre).total_cmp(&far(&self.world, *b, centre))).unwrap_or_else(|| panic!("no {sort}"))
    }

    fn units(&mut self, ids: Vec<Id>, duty: Duty) {
        self.order(Command::Units { ids, duty, queued: false, front: false, formation: None });
    }

    /// Wait for people of a class who have just been ordered.
    fn come(&mut self, class: &str) -> Vec<Id> {
        for _ in 0..120 * 5 {
            if !self.own(class).is_empty() {
                break;
            }
            self.wait(1);
        }
        self.own(class)
    }

    fn train(&mut self, building: Id, kind: &str, count: i32) {
        let kind = format!("units/{}/{kind}", self.civ);
        self.order(Command::Train { ids: vec![building], kind, count, front: false });
    }

    fn rally(&mut self, target: Id, errand: Errand) {
        let place = self.world.body(target).unwrap().position;
        let centre = self.one("CivilCentre");
        self.order(Command::Rally { ids: vec![centre], points: vec![Rally { place, target: Some(target), errand }], queued: false });
    }

    /// Put up a building near the centre and return its site.
    fn build(&mut self, ids: Vec<Id>, kind: &str) -> Id {
        let name = format!("structures/{}/{kind}", self.civ);
        let (x, z) = place(&self.world, self.one("CivilCentre"));
        let spots = (6..34).flat_map(|ring| (0..32).map(move |i| (ring as f32 * 6.0, i as f32 * std::f32::consts::TAU / 32.0)));
        let spots: Vec<Vec2> = spots.map(|(far, turn)| at((x + far * turn.cos()) as i32, (z + far * turn.sin()) as i32)).collect();
        for spot in spots {
            let (spot, angle, problem) = self.world.suggest(&name, 1, spot, Fixed::ZERO, false);
            if problem.is_none() {
                let before: Vec<Id> = self.world.ids().collect();
                self.order(Command::Construct { ids, kind: name.clone(), place: spot, angle, go_on: true, queued: false, front: false, formation: None });
                return self.world.ids().find(|id| !before.contains(id) && self.world.object(*id).is_some_and(|o| o.foundation.is_some())).unwrap_or_else(|| panic!("no site for {name} in lesson {}: {:?}", self.number(), self.world.events.iter().filter(|e| matches!(e, Event::Message(..))).collect::<Vec<_>>()));
            }
        }
        panic!("no room for {name}");
    }

    fn complete(&mut self, site: Id) {
        let builders: Vec<Id> = self.own("Worker").into_iter().filter(|id| self.world.object(*id).is_some_and(|o| o.kind.name.contains("civilian") || o.kind.name.contains("infantry"))).collect();
        self.units(builders, Duty::Repair { target: site, go_on: false });
        for _ in 0..200 * 5 {
            if self.world.object(site).is_none_or(|o| o.foundation.is_none()) {
                return;
            }
            self.wait(1);
        }
        panic!("{site} was not completed");
    }

    fn research(&mut self, building: Id, name: &str) {
        self.order(Command::Research { id: building, name: name.to_owned(), front: false });
        assert!(self.world.deals_with(1, name), "{name} is not researched");
    }
}

#[test]
fn introduction() {
    let mut l = Lesson::new("introductory_tutorial", "spart");
    l.expect(1);
    l.ready();
    let civilians = l.own("Civilian");
    let centre = l.one("CivilCentre");
    // Something else changes nothing.
    let wood = l.stock("tree");
    l.units(civilians[..1].to_vec(), Duty::Gather(wood));
    l.expect(2);
    let fruit = l.stock("fruit");
    l.units(civilians[..1].to_vec(), Duty::Gather(fruit));
    l.expect(3);
    let soldiers = l.own("CitizenSoldier");
    l.units(soldiers, Duty::Gather(wood));
    l.expect(4);
    // One alone is taken back with a hint.
    l.train(centre, "infantry_spearman_b", 1);
    assert!(l.tutorial().warning().is_some_and(|w| w.contains("batch")));
    assert!(l.world.object(centre).unwrap().production.queue.is_empty());
    l.train(centre, "infantry_javelineer_b", 5);
    assert_eq!(l.tutorial().warning(), Some("Click on the Hoplite icon."));
    l.train(centre, "infantry_spearman_b", 5);
    l.expect(5);
    assert_eq!(l.tutorial().warning(), None);
    let house = l.build(civilians.clone(), "house");
    l.expect(6);
    l.complete(house);
    let hoplites = l.come("Spearman");
    let store = l.build(hoplites, "storehouse");
    l.expect(7);
    l.complete(store);
    l.train(centre, "infantry_javelineer_b", 5);
    l.expect(8);
    let farmstead = l.build(civilians.clone(), "farmstead");
    l.expect(9);
    l.complete(farmstead);
    l.expect(10);
    let field = l.build(civilians.clone(), "field");
    l.until(11, 90);
    l.complete(field);

    // A saved match goes on with the same lesson.
    let bytes = l.world.save().unwrap();
    l.world.restore(&bytes).unwrap();
    l.expect(11);
    let house = l.build(civilians.clone(), "house");
    l.expect(12);
    l.complete(house);
    l.rally(field, Errand::Gather);
    assert!(l.tutorial().warning().is_some());
    // From here on every other order brings back the hint, even when the rally point is already right.
    l.rally(wood, Errand::Gather);
    l.expect(12);
    let version = l.tutorial().version;
    l.units(civilians[..1].to_vec(), Duty::Gather(wood));
    assert!(l.tutorial().version > version && l.tutorial().warning().is_some_and(|w| w.contains("Civic Center")));
    l.expect(12);
    l.train(centre, "infantry_spearman_b", 5);
    l.expect(13);
    let barracks = l.build(civilians.clone(), "barracks");
    l.expect(14);
    l.complete(barracks);
    l.research(centre, "phase_town_generic");
    l.expect(15);
    l.until(16, 120);
    let throwers = l.come("Javelineer");
    let outpost = l.build(throwers, "outpost");
    l.expect(17);
    l.complete(outpost);
    l.rally(field, Errand::Gather);
    l.train(centre, "support_civilian", 5);
    l.expect(18);
    let tower = l.build(civilians.clone(), "defense_tower");
    l.expect(19);
    l.complete(tower);
    let forge = l.build(civilians.clone(), "forge");
    l.complete(forge);
    l.research(forge, "soldier_attack_melee_01");
    l.expect(20);
    l.until(21, 120);
    // The enemy is on the way.
    let enemies = l.world.of_player(2, "CitizenSoldier");
    assert!(!enemies.is_empty());
    let before = enemies.iter().map(|e| far(&l.world, *e, tower)).fold(f32::MAX, f32::min);
    l.wait(100);
    let after = enemies.iter().filter(|e| alive(&l.world, **e)).map(|e| far(&l.world, *e, tower)).fold(f32::MAX, f32::min);
    println!("{} attackers, distance {before} then {after}", enemies.len());
    assert!(after < before - 40.0);
    l.world.events.clear();
    l.world.command(2, &Command::Delete(enemies));
    l.world.step();
    l.expect(22);
    let market = l.build(civilians.clone(), "market");
    l.expect(22);
    let temple = l.build(civilians.clone(), "temple");
    l.expect(23);
    l.complete(market);
    l.complete(temple);
    for _ in 0..3 {
        let more = l.build(civilians.clone(), "defense_tower");
        l.complete(more);
    }
    l.world.players[1].resources = [Fixed::int(20000).into(); 4];
    l.research(centre, "phase_city_generic");
    l.expect(24);
    l.until(25, 120);
    let arsenal = l.build(civilians, "arsenal");
    l.complete(arsenal);
    let champions = l.world.of_player(2, "Champion").len();
    l.train(arsenal, "siege_ram", 1);
    l.expect(25);
    l.train(arsenal, "siege_ram", 1);
    l.expect(26);
    l.wait(1);
    println!("{champions} champions, {} are left", l.world.of_player(2, "Champion").len());
    assert!(l.world.of_player(2, "Champion").len() <= 6);
    let theirs = l.world.of_player(2, "CivilCentre");
    l.world.events.clear();
    l.world.command(2, &Command::Delete(theirs));
    l.world.step();
    l.expect(27);
    assert!(l.tutorial().is_last());
    assert_eq!(l.world.players[1].state, State::Won);
    assert_eq!(l.world.players[2].state, State::Defeated);
}

#[test]
fn economy() {
    let mut l = Lesson::new("starting_economy_walkthrough", "athen");
    (0..5).for_each(|_| l.ready());
    l.expect(6);
    let centre = l.one("CivilCentre");
    let civilians = l.own("Civilian");
    let fruit = l.stock("fruit");
    l.units(civilians.clone(), Duty::Gather(fruit));
    l.expect(7);
    let wood = l.stock("tree");
    let infantry: Vec<Id> = l.own("Infantry");
    l.units(infantry.clone(), Duty::Gather(wood));
    l.expect(8);
    let (riders, meat) = (l.own("Cavalry"), l.stock("meat"));
    l.units(riders.clone(), Duty::Gather(meat));
    l.expect(9);
    l.rally(fruit, Errand::Gather);
    assert!(l.tutorial().warning().is_some());
    l.rally(wood, Errand::Gather);
    l.expect(10);
    l.train(centre, "support_civilian", 5);
    assert_eq!(l.tutorial().warning(), Some("The second icon represents the Hoplites."));
    l.train(centre, "infantry_spearman_b", 5);
    l.expect(11);
    l.until(12, 90);
    let store = l.build(infantry.clone(), "storehouse");
    l.expect(13);
    l.complete(store);
    l.expect(14);
    l.order(Command::Rally { ids: vec![centre], points: Vec::new(), queued: false });
    l.expect(15);
    l.train(centre, "support_civilian", 5);
    l.expect(16);
    l.until(17, 90);
    l.ready();
    let first = l.build(civilians.clone(), "house");
    l.expect(18);
    let second = l.build(civilians.clone(), "house");
    l.expect(19);
    l.ready();
    let farmstead = l.build(civilians.clone(), "farmstead");
    l.expect(21);
    assert!(!l.tutorial().asks);
    l.complete(first);
    l.expect(21);
    l.complete(second);
    l.expect(22);
    l.complete(farmstead);
    let field = l.build(civilians.clone(), "field");
    l.expect(23);
    let meat = l.stock("meat");
    l.units(riders, Duty::Gather(meat));
    l.expect(24);
    l.rally(field, Errand::Repair);
    l.expect(25);
    l.train(centre, "support_civilian", 5);
    assert!(l.tutorial().warning().is_some());
    (0..3).for_each(|_| l.train(centre, "support_civilian", 1));
    l.expect(26);
    l.complete(field);
    l.research(farmstead, "gather_wicker_baskets");
    l.expect(27);
    let barracks = l.build(infantry.clone(), "barracks");
    l.expect(28);
    l.complete(barracks);
    l.expect(29);
    let more = l.build(civilians, "house");
    l.complete(more);
    l.research(centre, "phase_town_athen");
    l.expect(30);
    l.ready();
    let (stone, metal) = (l.stock("rock"), l.stock("ore"));
    l.units(infantry[..1].to_vec(), Duty::Gather(stone));
    l.expect(31);
    l.units(infantry[1..].to_vec(), Duty::Gather(metal));
    l.expect(32);
    assert!(l.tutorial().is_last() && !l.tutorial().asks);
}

