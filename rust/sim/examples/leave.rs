//! Whether everybody on a map who is not inside something can walk away from where the map put them: leave <map> [part of kind]
use data::map::Map;
use sim::commands::Command;
use sim::fixed::{Fixed, Vec2};
use sim::setup::{Settings, start};
use std::path::Path;

fn main() {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let data = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data");
    let map = Map::load(&data.join("maps").join(&arguments[0])).unwrap();
    let mut game = start(&data.join("simulation"), &map, &Settings::read(&map.settings).unwrap()).unwrap();
    let world = &mut game.world;
    let part = arguments.get(1).map_or("units/", String::as_str);
    let who: Vec<(u32, u8, String, Vec2)> = (0..world.objects.len()).filter_map(|id| {
        let o = world.objects[id].as_ref()?;
        let b = world.bodies[id].as_ref()?;
        (o.owner > 0 && o.kind.name.contains(part) && b.mover.is_some() && !b.away).then(|| (id as u32, o.owner, o.kind.name.clone(), b.position))
    }).collect();
    for (id, owner, _, at) in &who {
        let to = Vec2::new(at.x - Fixed::int(60), at.z + Fixed::int(40));
        let order: Command = serde_json::from_value(serde_json::json!({"Units": {"ids": [id], "duty": {"Walk": [to.x.to_f32(), to.z.to_f32()]}, "queued": false, "front": false, "formation": "special/formations/null"}})).unwrap();
        world.command(*owner, &order);
    }
    for turn in 0..60 {
        world.step();
        if part != "units/" && turn < 4 {
            for (id, _, name, _) in &who {
                let b = world.bodies[*id as usize].as_ref().unwrap();
                let m = b.mover.as_ref().unwrap();
                println!("{turn} {id} {name} at {:?} outline {:?} speed {:?} {:?} request {:?} ways {:?}", b.position, b.outline, m.speed, m.news, m.request, m.ways());
            }
        }
    }
    let mut stuck = 0;
    for (id, owner, name, at) in &who {
        let Some(b) = world.bodies[*id as usize].as_ref() else { continue };
        if (b.position - *at).length() < Fixed::ONE {
            stuck += 1;
            println!("stuck: {id} {name} of {owner} at {:.1} {:.1}", at.x.to_f32(), at.z.to_f32());
        }
    }
    println!("{stuck} of {} are stuck", who.len());
}
