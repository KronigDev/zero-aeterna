//! Shows what the simulation works with: the cells people can walk on, obstacles, ways and ranges. Only for the window for
//! developers.
use crate::game::Game;
use crate::runner::Request;
use godot::classes::{Image, image};
use godot::prelude::*;
use sim::fixed::{Fixed, Vec2};
use sim::ground::{Rect, USES};
use sim::motion::{Aim, Outline};
use sim::obstacles::Id;
use sim::world::World;

/// Lines as pairs of places. They lie at height 0, the display lifts them to the ground.
#[derive(Default)]
struct Lines(PackedVector3Array);

fn flat(v: Vec2) -> Vector3 {
    Vector3::new(v.x.to_f32(), 0.0, -v.z.to_f32())
}

impl Lines {
    /// Long lines get more points, so that they follow the ground.
    fn line(&mut self, from: Vec2, to: Vec2) {
        let (from, to) = (flat(from), flat(to));
        let pieces = (from.distance_to(to) / 6.0).ceil().max(1.0) as usize;
        for i in 0..pieces {
            self.0.push(from.lerp(to, i as f32 / pieces as f32));
            self.0.push(from.lerp(to, (i + 1) as f32 / pieces as f32));
        }
    }

    fn rect(&mut self, rect: &Rect) {
        let corner = |a: Fixed, b: Fixed| rect.center + Vec2::new(rect.u.x * a + rect.v.x * b, rect.u.z * a + rect.v.z * b);
        let (x, z) = (rect.half.x, rect.half.z);
        let corners = [corner(-x, -z), corner(x, -z), corner(x, z), corner(-x, z)];
        for i in 0..4 {
            self.line(corners[i], corners[(i + 1) % 4]);
        }
    }

    fn circle(&mut self, middle: Vec2, radius: Fixed) {
        let (middle, radius) = (flat(middle), radius.to_f32());
        let corners = (radius * 1.5).clamp(12.0, 160.0) as usize;
        let point = |i: usize| {
            let (sin, cos) = (i as f32 * std::f32::consts::TAU / corners as f32).sin_cos();
            middle + Vector3::new(sin * radius, 0.0, cos * radius)
        };
        for i in 0..corners {
            self.0.push(point(i));
            self.0.push(point(i + 1));
        }
    }

    fn outline(&mut self, outline: Outline, position: Vec2) {
        match outline {
            Outline::Round(radius) => self.circle(position, radius),
            Outline::Square(rect) => self.rect(&rect),
        }
    }
}

/// Everything that stands in the way, and all bodies that move.
fn obstructions(world: &World, standing: &mut Lines, moving: &mut Lines) {
    for obstacle in world.obstacles.all() {
        standing.rect(&obstacle.rect);
    }
    for body in world.objects.iter().flatten().filter_map(|o| world.body(o.id)).filter(|b| b.mover.is_some() && !b.away) {
        moving.outline(body.outline, body.position);
    }
}

/// The ways of units: the long one around buildings, the short one around others, and what they aim at.
fn ways(world: &World, ids: &[Id], long: &mut Lines, short: &mut Lines) {
    for body in ids.iter().filter_map(|id| world.body(*id)) {
        let Some(mover) = &body.mover else { continue };
        let (corners, detour) = mover.ways();
        for (points, lines) in [(corners, &mut *long), (detour, &mut *short)] {
            let mut at = body.position;
            for corner in points.iter().rev() {
                lines.line(at, *corner);
                lines.circle(*corner, Fixed::fraction(3, 5));
                at = *corner;
            }
        }
        if let Some(request) = &mover.request {
            let goal = match request.aim {
                Aim::Place(place) => Some((place, None)),
                Aim::Object(id) | Aim::Offset(id, _) => world.body(id).map(|b| (b.position, Some(b.outline))),
            };
            if let Some((place, outline)) = goal {
                match outline {
                    Some(outline) => short.outline(outline, place),
                    None => short.circle(place, Fixed::int(1)),
                }
                if let Some(max) = request.max.filter(|m| *m > Fixed::ONE) {
                    short.circle(place, max);
                }
            }
        }
    }
}

/// How far everybody sees and whom they have in their eye.
fn ranges(world: &World, ids: &[Id], sight: &mut Lines, targets: &mut Lines) {
    for (object, body) in ids.iter().filter_map(|id| Some((world.object(*id)?, world.body(*id)?))) {
        if object.kind.vision > Fixed::ZERO {
            sight.circle(body.position, object.kind.vision);
        }
        if let Some(Aim::Object(id)) = body.mover.as_ref().and_then(|m| m.request).map(|r| r.aim)
            && let Some(target) = world.body(id)
        {
            targets.line(body.position, target.position);
        }
    }
}

#[godot_api(secondary)]
impl Game {
    /// Lines of two colours for "obstructions", "ways" or "ranges" of some objects, or of everybody.
    #[func]
    fn inspect(&self, what: GString, ids: PackedInt32Array) -> Array<PackedVector3Array> {
        let (mut first, mut second) = (Lines::default(), Lines::default());
        self.ask(|world| {
            let ids: Vec<Id> = if ids.is_empty() { world.objects.iter().flatten().filter(|o| o.owner != 0 && o.inside.is_none()).map(|o| o.id).collect() } else { ids.as_slice().iter().map(|id| *id as Id).collect() };
            match what.to_string().as_str() {
                "obstructions" => obstructions(world, &mut first, &mut second),
                "ways" => ways(world, &ids, &mut first, &mut second),
                "ranges" => ranges(world, &ids, &mut first, &mut second),
                _ => {}
            }
        });
        array![&first.0, &second.0]
    }

    /// Where one can walk, drive, sail or build: every cell of the map as a point, the southern edge first. Blocked cells
    /// are red, darker where the ground alone is to blame; connected areas have the same colour if `areas` is set.
    #[func]
    fn passability(&self, usage: i64, areas: bool) -> Option<Gd<Image>> {
        let (side, points) = self.ask(|world| {
            let layer = world.ground.layer(USES[usage.clamp(0, USES.len() as i64 - 1) as usize]);
            let side = layer.blocked.size();
            let mut points = vec![0u8; (side * side * 4) as usize];
            for z in 0..side {
                for x in 0..side {
                    let colour: [u8; 4] = if layer.natural().get(x, z) {
                        [150, 20, 60, 150]
                    } else if layer.blocked.get(x, z) {
                        [255, 60, 20, 150]
                    } else if areas {
                        let number = layer.regions.of(x, z).unwrap_or(0).wrapping_mul(2_654_435_761);
                        [(number >> 24) as u8, (number >> 16) as u8, (number >> 8) as u8 | 64, 110]
                    } else {
                        [0; 4]
                    };
                    let at = ((z * side + x) * 4) as usize;
                    points[at..at + 4].copy_from_slice(&colour);
                }
            }
            (side, points)
        })?;
        Image::create_from_data(side, side, false, image::Format::RGBA8, &PackedByteArray::from(points))
    }

    /// Keep the state of the match from time to time, to be able to go back.
    #[func]
    fn warp(&self, on: bool) {
        if let Some(runner) = &self.runner {
            runner.request(Request::Warp(on));
        }
    }

    /// Go back in time by a few seconds.
    #[func]
    fn rewind(&mut self) {
        if let Some(runner) = &self.runner {
            runner.request(Request::Rewind);
            self.jumps += 1;
        }
    }

    /// Store the match, read it again and compare: whoever joins later has to see exactly the same. Returns what is wrong.
    #[func]
    fn check_saving(&self) -> GString {
        let Some(runner) = &self.runner else { return GString::new() };
        let before = self.ask(World::checksum);
        let result = runner.table.save().and_then(|state| runner.table.restore(&state));
        match result {
            Err(problem) => GString::from(&problem),
            Ok(()) if self.ask(World::checksum) != before => GString::from("the checksum is different"),
            Ok(()) => GString::new(),
        }
    }

    /// Only for tests of the network: from now on this computer has another match than everybody else.
    #[func]
    fn spoil(&self) {
        self.look_up(|w| w.players[1].resources[0] = sim::fixed::Long::default());
    }
}
