//! Units have to get where they are sent: around buildings, through crowds and close to their targets.
use sim::fixed::{Fixed, Vec2};
use sim::ground::{Ground, Obstacle, Rect, Use};
use sim::kind::{Motion, Passability};
use sim::motion::{Aim, Body, Mover, News, Outline, Request, announce, distance, step};
use sim::obstacles::{Obstacles, Standing};

struct Field {
    bodies: Vec<Option<Body>>,
    ground: Ground,
    obstacles: Obstacles,
    gave_up: usize,
}

fn at(x: i32, z: i32) -> Vec2 {
    Vec2::new(Fixed::int(x), Fixed::int(z))
}

impl Field {
    fn new() -> Self {
        Self { bodies: Vec::new(), ground: Ground::new(64, vec![1000; 65 * 65], Fixed::ZERO, false), obstacles: Obstacles::new(256), gave_up: 0 }
    }

    fn unit(&mut self, place: Vec2) -> u32 {
        let motion = Motion { walk_speed: Fixed::int(9), run_multiplier: Fixed::fraction(5, 3), acceleration: Fixed::int(18), instant_turn_angle: Fixed::fraction(3, 2), turn_rate: Fixed::int(8), weight: Fixed::int(10), passability: Passability::Default };
        self.bodies.push(Some(Body { away: false, fixed: false, position: place, previous: place, angle: Fixed::ZERO, previous_angle: Fixed::ZERO, outline: Outline::Round(Fixed::fraction(4, 5)), blocks: true, owner: 1, idle: true, mover: Some(Mover::new(&motion)) }));
        self.bodies.len() as u32 - 1
    }

    fn building(&mut self, place: Vec2, angle: Fixed, width: i32, depth: i32) -> u32 {
        let rect = Rect::new(place, angle, Fixed::int(width), Fixed::int(depth));
        self.bodies.push(Some(Body { away: false, fixed: false, position: place, previous: place, angle, previous_angle: angle, outline: Outline::Square(rect), blocks: true, owner: 1, idle: true, mover: None }));
        let id = self.bodies.len() as u32 - 1;
        self.obstacles.add(Standing { id, obstacle: Obstacle { rect, blocks_paths: true, blocks_buildings: true }, blocks_movement: true });
        let changed = std::mem::take(&mut self.obstacles.changed);
        self.ground.update(&changed, self.obstacles.all());
        id
    }

    fn body(&self, id: u32) -> &Body {
        self.bodies[id as usize].as_ref().unwrap()
    }

    fn send(&mut self, id: u32, aim: Aim, max: i32) {
        self.bodies[id as usize].as_mut().unwrap().go(Request { aim, min: Fixed::ZERO, max: Some(Fixed::int(max)) });
    }

    fn walking(&self) -> usize {
        self.bodies.iter().flatten().filter(|b| b.mover.as_ref().is_some_and(|m| m.request.is_some())).count()
    }

    /// Run until everybody has arrived; returns the number of turns.
    fn run(&mut self, most: usize) -> usize {
        for turn in 0..most {
            announce(&mut self.bodies, &self.ground, &self.obstacles);
            for body in self.bodies.iter_mut().flatten() {
                match body.mover.as_ref().and_then(|m| m.news) {
                    Some(News::Arrived) => body.stop(),
                    Some(News::Failed) => {
                        self.gave_up += 1;
                        body.stop();
                    }
                    _ => (),
                }
            }
            if self.walking() == 0 {
                return turn;
            }
            step(&mut self.bodies, &self.ground, &self.obstacles);
            self.check_buildings();
        }
        let stuck: Vec<_> = self.bodies.iter().flatten().filter(|b| b.mover.as_ref().is_some_and(|m| m.request.is_some())).map(|b| (b.position.x.to_f32(), b.position.z.to_f32())).take(8).collect();
        panic!("{} units are still walking after {most} turns: {stuck:?}", self.walking());
    }

    fn check_buildings(&self) {
        for unit in self.bodies.iter().flatten().filter(|b| b.mover.is_some()) {
            for building in self.bodies.iter().flatten().filter(|b| b.mover.is_none()) {
                let Outline::Square(rect) = building.outline else { continue };
                let apart = rect.distance(unit.position).to_f32();
                assert!(apart > 0.75, "a unit of radius 0.8 is {apart} away from a building");
            }
        }
    }
}

#[test]
fn walks_straight_in_the_expected_time() {
    let mut field = Field::new();
    let unit = field.unit(at(50, 50));
    field.send(unit, Aim::Place(at(140, 50)), 0);
    let turns = field.run(200);
    // 90 units at speed 9 take 10 seconds, turning around and speeding up a bit more.
    assert!((50..=54).contains(&turns), "{turns} turns");
    assert!((field.body(unit).position - at(140, 50)).length() <= Fixed::ONE);
    assert_eq!(field.gave_up, 0);
}

#[test]
fn walks_around_a_building() {
    let mut field = Field::new();
    field.building(at(100, 100), Fixed::fraction(3, 10), 40, 20);
    let unit = field.unit(at(100, 70));
    field.send(unit, Aim::Place(at(100, 130)), 0);
    let turns = field.run(300);
    assert!((35..=60).contains(&turns), "{turns} turns");
    assert_eq!(field.gave_up, 0);
}

#[test]
fn gets_close_to_a_building_and_no_closer() {
    for (x, z) in [(60, 60), (150, 80), (95, 160), (130, 130)] {
        for reach in [1, 2, 10] {
            let mut field = Field::new();
            let building = field.building(at(100, 100), Fixed::fraction(7, 10), 30, 20);
            let unit = field.unit(at(x, z));
            field.send(unit, Aim::Object(building), reach);
            field.run(200);
            assert_eq!(field.gave_up, 0);
            let (a, b) = (field.body(unit), field.body(building));
            assert!(distance(a.outline, a.position, b.outline, b.position) <= Fixed::int(reach) + Fixed(8));
        }
    }
}

#[test]
fn a_crowd_fits_through_a_gate() {
    let mut field = Field::new();
    field.building(at(60, 128), Fixed::ZERO, 120, 6);
    field.building(at(192, 128), Fixed::ZERO, 128, 6); // leaves a gap of 8
    let units: Vec<u32> = (0..100).map(|i| field.unit(at(100 + i % 10 * 3, 60 + i / 10 * 3))).collect();
    for (i, &unit) in units.iter().enumerate() {
        field.send(unit, Aim::Place(at(100 + i as i32 % 10 * 3, 170 + i as i32 / 10 * 3)), 0);
    }
    let turns = field.run(400);
    assert!(turns < 200, "{turns} turns");
    assert_eq!(field.gave_up, 0);
}

#[test]
fn a_group_finds_room_at_the_same_place() {
    let mut field = Field::new();
    let units: Vec<u32> = (0..60).map(|i| field.unit(at(60 + i % 10 * 3, 60 + i / 10 * 3))).collect();
    for &unit in &units {
        field.send(unit, Aim::Place(at(170, 150)), 12);
    }
    field.run(300);
    // The place is full, so those outside may give up, but everybody has to get close.
    assert!(field.gave_up < 25, "{} gave up", field.gave_up);
    let near = units.iter().filter(|&&u| (field.body(u).position - at(170, 150)).length() < Fixed::int(18)).count();
    assert_eq!(near, 60);
    for _ in 0..40 {
        step(&mut field.bodies, &field.ground, &field.obstacles);
    }
    let places: Vec<Vec2> = units.iter().map(|&u| field.body(u).position).collect();
    let mut close = 0;
    for (i, a) in places.iter().enumerate() {
        close += places[..i].iter().filter(|b| (**b - *a).length() < Fixed::ONE).count();
    }
    assert!(close < 6, "{close} pairs stand inside each other");
}

#[test]
fn catches_a_walking_target() {
    let mut field = Field::new();
    let (hunter, prey) = (field.unit(at(60, 60)), field.unit(at(80, 100)));
    field.bodies[hunter as usize].as_mut().unwrap().mover.as_mut().unwrap().multiplier = Fixed::fraction(3, 2);
    field.send(prey, Aim::Place(at(200, 60)), 0);
    field.send(hunter, Aim::Object(prey), 2);
    for turn in 0..100 {
        announce(&mut field.bodies, &field.ground, &field.obstacles);
        if field.body(hunter).mover.as_ref().unwrap().news == Some(News::Arrived) {
            assert!(turn > 10);
            return;
        }
        step(&mut field.bodies, &field.ground, &field.obstacles);
    }
    panic!("never caught");
}

#[test]
fn walks_around_people_who_stand_in_the_way() {
    let mut field = Field::new();
    for i in 0..12 {
        field.unit(at(100, 90 + i * 2));
    }
    let unit = field.unit(at(80, 101));
    field.send(unit, Aim::Place(at(125, 101)), 0);
    let turns = field.run(200);
    assert!((30..80).contains(&turns), "{turns} turns");
    assert_eq!(field.gave_up, 0);
}

#[test]
fn unreachable_places_are_given_up() {
    let mut field = Field::new();
    field.building(at(128, 128), Fixed::ZERO, 256, 6);
    let unit = field.unit(at(100, 60));
    field.send(unit, Aim::Place(at(100, 200)), 0);
    for _ in 0..400 {
        announce(&mut field.bodies, &field.ground, &field.obstacles);
        step(&mut field.bodies, &field.ground, &field.obstacles);
        if field.body(unit).mover.as_ref().unwrap().news == Some(News::Failed) {
            assert!(field.body(unit).position.z > Fixed::int(110), "it should wait as close as possible");
            return;
        }
    }
    panic!("never gave up");
}

#[test]
fn same_result_for_any_number_of_threads() {
    let result = |threads| {
        rayon::ThreadPoolBuilder::new().num_threads(threads).build().unwrap().install(|| {
            let mut field = Field::new();
            field.building(at(128, 128), Fixed::fraction(1, 2), 60, 20);
            for i in 0..300 {
                let unit = field.unit(at(60 + i % 20 * 2, 60 + i / 20 * 2));
                field.send(unit, Aim::Place(at(200 - i % 20 * 2, 200 - i / 20 * 2)), 0);
            }
            for _ in 0..100 {
                step(&mut field.bodies, &field.ground, &field.obstacles);
            }
            field.bodies.iter().flatten().map(|b| (b.position, b.angle)).collect::<Vec<_>>()
        })
    };
    let expected = result(1);
    assert!(result(2) == expected && result(7) == expected);
}

#[test]
fn ground_is_flat_and_free() {
    assert!(!Field::new().ground.layer(Use::BuildOnLand).blocked.get(128, 128));
}
