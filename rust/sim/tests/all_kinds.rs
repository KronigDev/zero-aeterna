//! Every unit, building and natural object of the game must be readable.
use data::templates::Templates;
use sim::fixed::Fixed;
use sim::kind::{Kind, Solid, Words};

#[test]
fn all_kinds_can_be_read() {
    let templates = Templates::new(concat!(env!("CARGO_MANIFEST_DIR"), "/../../data/simulation/templates"));
    let (mut words, mut problems, mut count) = (Words::default(), Vec::new(), 0);
    for name in templates.names().unwrap().iter().filter(|n| ["units/", "structures/", "gaia/"].iter().any(|p| n.starts_with(p))) {
        let node = templates.load(name, &mut Vec::new()).unwrap();
        match Kind::read(name, &node, &mut words) {
            Ok(_) => count += 1,
            Err(problem) => problems.push(problem),
        }
    }
    assert!(problems.is_empty(), "{} of {}: {:#?}", problems.len(), count + problems.len(), &problems[..problems.len().min(20)]);
    assert!(count > 1500, "only {count}");
    println!("{count} kinds are fine");
}

#[test]
fn known_values() {
    let templates = Templates::new(concat!(env!("CARGO_MANIFEST_DIR"), "/../../data/simulation/templates"));
    let mut words = Words::default();
    let mut kind = |name: &str| Kind::read(name, &templates.load(name, &mut Vec::new()).unwrap(), &mut words).unwrap();
    let house = kind("structures/athen/house");
    assert_eq!((house.population_bonus, house.cost.as_ref().unwrap().resources[1]), (10, Fixed::int(150)));
    assert!(matches!(house.obstruction.unwrap().solid, Solid::Static(parts) if parts.len() == 1));
    let civilian = kind("units/athen/support_civilian");
    assert!(civilian.gatherer.unwrap().rates.len() >= 8 && civilian.builder.is_some() && civilian.motion.is_some());
}
