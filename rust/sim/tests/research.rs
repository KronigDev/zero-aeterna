//! Technologies and auras have to change exactly the values that they name.
use sim::arms::Form;
use sim::fixed::{Fixed, Vec2};
use sim::ground::Ground;
use sim::kinds::Kinds;
use sim::obstacles::Id;
use sim::players::Player;
use sim::research::Offer;
use sim::world::World;
use std::path::Path;

fn at(x: i32, z: i32) -> Vec2 {
    Vec2::new(Fixed::int(x), Fixed::int(z))
}

fn world(civs: &[&str]) -> World {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/simulation");
    let mut players = vec![Player::new("Gaia", "gaia")];
    players.extend(civs.iter().map(|c| Player::new(c, c)));
    players.iter_mut().for_each(|p| p.resources = [Fixed::int(20000).into(); 4]);
    World::new(Kinds::new(&root).unwrap(), Ground::new(64, vec![1000; 65 * 65], Fixed::ZERO, false), players)
}

fn add(world: &mut World, name: &str, owner: u8, x: i32, z: i32) -> Id {
    let id = world.add(name, owner, at(x, z), Fixed::ZERO).unwrap();
    world.update_ground();
    id
}

fn hack(world: &World, id: Id) -> f32 {
    world.object(id).unwrap().kind.arms.attack(Form::Melee).unwrap().effect.damage[0].to_f32()
}

fn health(world: &World, id: Id) -> (f32, f32) {
    let object = world.object(id).unwrap();
    (object.health.to_f32(), object.kind.health.as_ref().unwrap().max.to_f32())
}

fn near(a: f32, b: f32) -> bool {
    (a - b).abs() < 0.001 * b.abs().max(1.0)
}

#[test]
fn research_changes_values_of_existing_and_new_units() {
    let mut world = world(&["athen", "rome"]);
    let own = add(&mut world, "units/athen/infantry_spearman_b", 1, 60, 60);
    let foreign = add(&mut world, "units/athen/infantry_spearman_b", 2, 160, 160);
    world.step();
    let before = hack(&world, own);
    world.learn(1, "soldier_attack_melee_01");
    assert!(near(hack(&world, own), before * 1.15), "{} {before}", hack(&world, own));
    assert!(near(hack(&world, foreign), before), "only for the one who has researched it");
    let new = add(&mut world, "units/athen/infantry_spearman_b", 1, 70, 60);
    assert!(near(hack(&world, new), before * 1.15));
    world.learn(1, "soldier_attack_melee_02");
    assert!(hack(&world, own) > before * 1.3, "both technologies count");
}

#[test]
fn health_keeps_its_share() {
    let mut world = world(&["athen"]);
    let hurt = add(&mut world, "units/athen/infantry_spearman_b", 1, 60, 60);
    let sound = add(&mut world, "units/athen/infantry_spearman_b", 1, 70, 60);
    world.step();
    let (_, max) = health(&world, hurt);
    world.object_mut(hurt).unwrap().health = Fixed::int(max as i32 / 2);
    let technology = world.kinds.technologies.values().find(|t| t.modifications.iter().any(|m| m.value == "Health/Max") && t.name.contains("health")).map(|t| t.name.clone());
    // Raise it through an object that everybody has: the technology for soldiers' health.
    let name = technology.unwrap();
    println!("{name}");
    let before = health(&world, sound);
    world.learn(1, &name);
    let after = health(&world, sound);
    assert_eq!(after.0, after.1, "unhurt stays unhurt");
    assert!(near(health(&world, hurt).0 / health(&world, hurt).1, 0.5));
    assert!(after.1 >= before.1);
}

#[test]
fn phases_need_buildings() {
    let mut world = world(&["athen"]);
    let center = add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
    world.step();
    assert!(world.players[1].researched.contains("phase_village"), "comes by itself");
    let offers = world.offers(center);
    assert!(offers.contains(&Offer::One("phase_town_athen".into())), "{offers:?}");
    assert!(!world.can_research(1, "phase_town_athen"));
    for i in 0..5 {
        add(&mut world, "structures/athen/house", 1, 40 + i * 18, 40);
    }
    assert!(world.can_research(1, "phase_town_athen"));
    let before = world.players[1].resources;
    assert!(world.research(center, "phase_town_athen", false));
    assert!(!world.research(center, "phase_town_athen", false), "not twice at the same time");
    assert!(world.players[1].resources[0] < before[0]);
    let mut turns = 0;
    while !world.players[1].researched.contains("phase_town") {
        world.step();
        turns += 1;
        assert!(turns < 1000);
    }
    println!("town phase after {} s", turns as f32 / 5.0);
    assert!(world.offers(center).iter().any(|o| matches!(o, Offer::One(n) if n.starts_with("phase_city"))));
}

#[test]
fn chain_of_technologies_moves_on() {
    let mut world = world(&["athen"]);
    let storehouse = add(&mut world, "structures/athen/storehouse", 1, 100, 100);
    world.step();
    world.learn(1, "phase_town");
    let first = world.offers(storehouse);
    let Some(Offer::One(name)) = first.first().cloned() else { panic!("{first:?}") };
    world.learn(1, &name);
    let second = world.offers(storehouse);
    assert_eq!(first.len(), second.len());
    assert_ne!(first[0], second[0], "{second:?}");
}

#[test]
fn heroes_help_only_those_nearby() {
    let mut world = world(&["athen", "athen"]);
    let near_by = add(&mut world, "units/athen/infantry_spearman_b", 1, 100, 110);
    let far = add(&mut world, "units/athen/infantry_spearman_b", 1, 220, 220);
    let foreign = add(&mut world, "units/athen/infantry_spearman_b", 2, 100, 90);
    let hero = add(&mut world, "units/athen/hero_iphicrates", 1, 100, 100);
    world.step();
    let auras = |world: &World, id| world.object(id).unwrap().auras.iter().map(|a| world.kinds.auras[*a as usize].aura.name.clone()).collect::<Vec<_>>();
    assert!(!auras(&world, near_by).is_empty());
    assert!(auras(&world, far).is_empty() && auras(&world, foreign).is_empty() && auras(&world, hero).iter().all(|a| !a.contains("iphicrates_1")));
    let resistance = |world: &World, id| world.object(id).unwrap().kind.arms.resistance.as_ref().unwrap().damage[1].to_f32();
    let helped = resistance(&world, near_by);
    assert!(helped > resistance(&world, far), "{helped} {}", resistance(&world, far));
    world.remove(hero);
    world.step();
    assert!(auras(&world, near_by).is_empty());
    assert_eq!(resistance(&world, near_by), resistance(&world, far), "the values go back");
}

#[test]
fn heroes_are_limited() {
    let mut world = world(&["athen"]);
    let center = add(&mut world, "structures/athen/civil_centre", 1, 128, 128);
    world.step();
    assert_eq!(world.players[1].limit("Hero"), Some(1));
    assert_eq!(world.players[1].limit("CivilCentre"), Some(1), "only one before the town phase");
    assert!(world.found("structures/athen/civil_centre", 1, at(40, 40), Fixed::ZERO).is_err());
    world.learn(1, "phase_town");
    assert_eq!(world.players[1].limit("CivilCentre"), None);
    assert_eq!(world.players[1].sort_counts["CivilCentre"], 1);
    world.remove(center);
    assert_eq!(world.players[1].sort_counts["CivilCentre"], 0);
}

#[test]
fn every_people_starts_and_every_technology_works() {
    let civs = ["athen", "brit", "cart", "gaul", "germ", "han", "iber", "kush", "mace", "maur", "pers", "ptol", "rome", "sele", "spart"];
    for civ in civs {
        let mut world = world(&[civ]);
        let units: Vec<String> = ["civil_centre", "barracks", "temple", "stable", "house", "fortress"].iter().map(|b| format!("structures/{civ}/{b}")).filter(|n| world.kinds.exists(n)).collect();
        let buildings: Vec<Id> = units.iter().enumerate().map(|(i, n)| add(&mut world, n, 1, 45 + (i as i32 % 3) * 70, 60 + (i as i32 / 3) * 90)).collect();
        world.step();
        for building in &buildings {
            for name in world.trains(*building) {
                add(&mut world, &name, 1, 200, 200);
            }
        }
        let names: Vec<String> = world.kinds.technologies.keys().cloned().collect();
        for name in &names {
            world.learn(1, name);
        }
        world.step();
        assert_eq!(names.iter().filter(|n| !world.players[1].researched.contains(*n)).count(), 0);
        assert!(world.objects.iter().flatten().all(|o| o.kind.health.as_ref().is_none_or(|h| h.max > Fixed::ZERO && o.health <= h.max)), "{civ}");
        assert!(world.players[1].most_population >= 200 && world.players[1].most_population <= 400, "{civ}: {}", world.players[1].most_population);
    }
}
