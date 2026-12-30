//! Orders come from other computers, and those may send anything. No order may stop the match.
mod common;
use common::{add, at, flat};
use sim::arms::Stance;
use sim::commands::{Cheat, Command, Duty, Errand, Hunt, Piece};
use sim::fixed::{Fixed, Vec2};
use sim::obstacles::Id;
use sim::town::Rally;
use sim::world::World;

/// Small random numbers, the same in every run.
struct Dice(u64);

impl Dice {
    fn roll(&mut self, sides: usize) -> usize {
        self.0 = self.0.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        (self.0 >> 33) as usize % sides.max(1)
    }

    fn yes(&mut self) -> bool {
        self.roll(2) == 0
    }

    fn pick<T: Clone>(&mut self, from: &[T]) -> T {
        from[self.roll(from.len())].clone()
    }

    fn number(&mut self) -> Fixed {
        let usual = Fixed::int(self.roll(450) as i32 - 20);
        self.pick(&[usual, usual, usual, usual, Fixed(i32::MIN), Fixed(i32::MAX), Fixed(0), Fixed(-1), Fixed::int(20_000), Fixed::int(-20_000)])
    }

    fn place(&mut self) -> Vec2 {
        Vec2::new(self.number(), self.number())
    }

    fn count(&mut self) -> i32 {
        self.pick(&[1, 5, 50, 0, -1, i32::MAX, i32::MIN])
    }

    fn small(&mut self) -> u8 {
        self.pick(&[0, 1, 2, 3, 4, 7, 255])
    }

    fn id(&mut self, world: &World) -> Id {
        let known = 1 + self.roll(world.objects.iter().flatten().map(|o| o.id).max().unwrap_or(1) as usize) as Id;
        self.pick(&[known, known, known, known, known, known, 0, Id::MAX])
    }

    /// Some of them twice.
    fn ids(&mut self, world: &World) -> Vec<Id> {
        if self.yes() {
            let own: Vec<Id> = world.objects.iter().flatten().filter(|o| o.owner == 1).map(|o| o.id).collect();
            if !own.is_empty() {
                return (0..=self.roll(12)).map(|_| self.pick(&own)).collect();
            }
        }
        (0..self.roll(6)).map(|_| self.id(world)).collect()
    }

    fn text(&mut self) -> String {
        const TEXTS: [&str; 16] = [
            "", "x", "units/athen/support_civilian", "units/athen/infantry_spearman_b", "units/athen/cavalry_javelineer_b", "structures/athen/house", "structures/athen/barracks", "structures/athen/field", "structures/athen/dock",
            "structures/athen/wall_tower", "structures/athen/wall_long", "food.fruit", "special/formations/box", "special/formations/null", "phase_town_athen", "Soldier Structure+!House",
        ];
        self.pick(&TEXTS).to_owned()
    }

    fn hunt(&mut self, world: &World) -> Hunt {
        let class = |dice: &mut Self| dice.yes().then(|| dice.text());
        Hunt { capture: self.yes(), only: class(self), except: class(self), veto: self.ids(world) }
    }

    fn duty(&mut self, world: &World) -> Duty {
        let (place, target) = (self.place(), self.id(world));
        match self.roll(18) {
            0 => Duty::Walk(place),
            1 => Duty::AttackWalk(place, self.hunt(world)),
            2 => Duty::Patrol(place, self.hunt(world)),
            3 => Duty::Attack { target, capture: self.yes() },
            4 => Duty::Heal(target),
            5 => Duty::Repair { target, go_on: self.yes() },
            6 => Duty::Gather(target),
            7 => Duty::GatherNear { place, resource: self.text(), kind: self.text() },
            8 => Duty::Return(target),
            9 => Duty::Garrison(target),
            10 => Duty::Occupy(target),
            11 => Duty::Guard(target),
            12 => Duty::Treasure(target),
            13 => Duty::TreasureNear(place),
            14 => Duty::Trade { target, source: self.yes().then(|| self.id(world)), route: (0..self.roll(4)).map(|_| self.place()).collect() },
            15 => Duty::CancelTrade(target),
            16 => Duty::Stop,
            _ => Duty::CallToArms(place, self.hunt(world)),
        }
    }

    fn errand(&mut self, world: &World) -> Errand {
        match self.roll(9) {
            0 => Errand::Any,
            1 => Errand::Walk,
            2 => Errand::AttackWalk(self.hunt(world)),
            3 => Errand::Patrol(self.hunt(world)),
            4 => Errand::Attack { capture: self.yes() },
            5 => Errand::GatherNear { resource: self.text(), kind: self.text() },
            6 => Errand::Repair,
            7 => Errand::Trade { source: self.yes().then(|| self.id(world)) },
            _ => Errand::TreasureNear,
        }
    }

    fn cheat(&mut self, world: &World) -> Cheat {
        match self.roll(8) {
            0 => Cheat::Resource(self.small(), self.count()),
            1 => Cheat::Convert { ids: self.ids(world), player: self.yes().then(|| self.small()) },
            2 => Cheat::Kill(self.ids(world)),
            3 => Cheat::Create { building: self.yes().then(|| self.id(world)), kinds: vec![self.text()], count: self.count().min(5) },
            4 => Cheat::Research(self.text()),
            5 => Cheat::ResearchNumber { building: self.id(world), number: self.pick(&[0, 1, 9, usize::MAX]), upper: self.yes() },
            6 => Cheat::Promote(self.ids(world)),
            _ => Cheat::Everything(self.count()),
        }
    }

    fn command(&mut self, world: &World) -> Command {
        let ids = self.ids(world);
        let (id, kind, place, angle) = (self.id(world), self.text(), self.place(), self.number());
        let (queued, front) = (self.yes(), self.yes());
        match self.roll(36) {
            0..=5 => Command::Units { ids, duty: self.duty(world), queued, front, formation: self.yes().then(|| self.text()) },
            6 => Command::Spread { places: ids.into_iter().map(|i| (i, self.place())).collect(), hunt: self.yes().then(|| self.hunt(world)), queued, front },
            7 => Command::Formation { ids, name: kind },
            8 => Command::BackToWork(ids),
            9 => Command::RemoveGuard(ids),
            10 => Command::Stance { ids, stance: Stance::None },
            11 => Command::Pack { ids, pack: self.yes(), queued, front },
            12 => Command::LeaveTurret(ids),
            13 | 14 => Command::Train { ids, kind, count: self.count(), front },
            15 => Command::Research { id, name: kind, front },
            16 => Command::StopProduction { id, number: self.pick(&[0, 1, 2, u32::MAX]) },
            17 => Command::AutoQueue { ids, on: queued },
            18 | 19 => Command::Construct { ids, kind, place, angle, go_on: self.yes(), queued, front, formation: self.yes().then(|| self.text()) },
            20 => Command::Site { by: id, kind, place, angle },
            21 => Command::Wall { ids, pieces: (0..self.roll(5)).map(|_| Piece { kind: self.text(), place: self.place(), angle: self.number(), is_tower: self.yes() }).collect(), start: self.yes().then(|| self.id(world)), end: self.yes().then(|| self.id(world)), go_on: front, queued },
            22 => Command::Delete(ids.into_iter().take(2).flat_map(|i| [i, i]).collect()),
            23 => Command::FocusFire { ids, target: id, queued, front },
            24 => Command::Rally { ids, points: (0..self.roll(4)).map(|_| Rally { place: self.place(), target: self.yes().then(|| self.id(world)), errand: self.errand(world) }).collect(), queued },
            25 => Command::Unload { holder: id, ids },
            26 => Command::UnloadKind { holders: ids, group: kind, owner: self.small(), all: queued },
            27 => Command::UnloadAll(ids),
            28 => Command::UnloadTurrets(ids),
            29 => Command::Alarm { ids, raise: queued },
            30 => Command::LockGate { ids, lock: queued },
            31 => Command::Upgrade { ids, kind },
            32 => Command::Barter { sell: self.small(), buy: self.small(), amount: self.count() },
            33 => Command::Tribute { to: self.small(), amounts: [self.number().into(), self.number().into(), self.number().into(), self.number().into()] },
            34 => self.pick(&[Command::Diplomacy { to: 2, stance: -128 }, Command::Diplomacy { to: 255, stance: 1 }, Command::Spy(255), Command::Spy(2), Command::AskAttack(255), Command::TradingGoods([255, 1, 0, 100]), Command::ShareDropsites { ids, shared: queued }, Command::CancelUpgrade(vec![id, id])]),
            _ => Command::Cheat(self.cheat(world)),
        }
    }
}

fn town() -> World {
    let mut world = flat(100, &["athen", "rome", "gaul"], 30_000);
    add(&mut world, "structures/athen/civil_centre", 1, 100, 100);
    add(&mut world, "structures/rome/civil_centre", 2, 300, 300);
    for (i, kind) in ["house", "barracks", "stable", "market", "temple", "storehouse", "farmstead", "defense_tower", "fortress", "arsenal", "wall_tower", "wall_gate"].iter().enumerate() {
        add(&mut world, &format!("structures/athen/{kind}"), 1, 40 + 45 * (i as i32 % 6), 180 + 50 * (i as i32 / 6));
    }
    for (i, kind) in ["support_civilian", "infantry_spearman_b", "infantry_slinger_b", "cavalry_javelineer_b", "support_healer_b", "support_trader", "siege_lithobolos_packed", "hero_pericles"].iter().enumerate() {
        (0..4).for_each(|n| { add(&mut world, &format!("units/athen/{kind}"), 1, 60 + 8 * i as i32, 130 + 5 * n); });
    }
    (0..6).for_each(|n| { add(&mut world, "units/rome/infantry_swordsman_b", 2, 250 + 5 * n, 250); });
    (0..6).for_each(|n| { add(&mut world, "gaia/tree/oak", 0, 130 + 5 * n, 60); });
    world
}

#[test]
fn nonsense_does_not_stop_the_match() {
    // Several matches at once, so that it takes less time.
    std::thread::scope(|scope| {
        for seed in 0..12u64 {
            scope.spawn(move || {
                let mut dice = Dice(seed * 7919 + 1);
                let mut world = town();
                world.rules.cheats = seed % 3 == 0;
                for _ in 0..120 {
                    for _ in 0..6 {
                        let mut command = dice.command(&world);
                        let wrong = format!("{command:?}");
                        if command.tidy(world.ground.side()) {
                            let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| world.command(1, &command)));
                            assert!(result.is_ok(), "seed {seed}: {wrong}");
                        }
                    }
                    (0..5).for_each(|_| world.step());
                }
            });
        }
    });
}

#[test]
fn what_is_too_much_is_left_out() {
    let mut walk = Command::Units { ids: vec![1], duty: Duty::Walk(Vec2::new(Fixed(i32::MIN), Fixed(i32::MAX))), queued: false, front: false, formation: None };
    assert!(walk.tidy(400));
    assert_eq!(walk, Command::Units { ids: vec![1], duty: Duty::Walk(at(-100, 500)), queued: false, front: false, formation: None });
    assert!(!Command::Delete(vec![1; 100_000]).tidy(400));
    assert!(!Command::Research { id: 1, name: "x".repeat(1000), front: false }.tidy(400));
    // What players really order stays as it is.
    let usual = Command::Units { ids: vec![3, 4], duty: Duty::Walk(at(120, 380)), queued: true, front: false, formation: Some("special/formations/box".into()) };
    let mut tidied = usual.clone();
    assert!(tidied.tidy(400) && tidied == usual);
}
