//! Help for players who place buildings: docks turn to the water, houses snap to their neighbours, walls are put
//! together from pieces. All of this happens before a command is given, so exact numbers do not matter here.
use crate::commands::Piece;
use crate::fixed::{Fixed, PI, Vec2};
use crate::kind::{Amounts, Shape, Solid};
use crate::obstacles::Id;
use crate::world::World;
use std::f64::consts::TAU;

/// Edges closer than this attract a building.
const SNAP_DISTANCE: f64 = 5.0;
const ALMOST: f64 = 1e-3;

#[derive(Clone, Copy, Debug, PartialEq)]
struct P(f64, f64);

impl P {
    fn of(v: Vec2) -> Self {
        Self(f64::from(v.x.0) / 65536.0, f64::from(v.z.0) / 65536.0)
    }

    fn fixed(self) -> Vec2 {
        Vec2::new(fixed(self.0), fixed(self.1))
    }

    fn plus(self, other: Self, factor: f64) -> Self {
        Self(self.0 + other.0 * factor, self.1 + other.1 * factor)
    }

    fn dot(self, other: Self) -> f64 {
        self.0 * other.0 + self.1 * other.1
    }

    fn away(self, other: Self) -> f64 {
        (self.0 - other.0).hypot(self.1 - other.1)
    }
}

fn fixed(value: f64) -> Fixed {
    Fixed((value * 65536.0).round() as i32)
}

fn number(value: Fixed) -> f64 {
    f64::from(value.0) / 65536.0
}

#[derive(Clone, Copy)]
struct Edge {
    begin: P,
    end: P,
    normal: P,
    angle: f64,
    signed: f64,
    offset: f64,
    /// An edge seen from inside, to line up walls with walls.
    inner: bool,
}

impl Edge {
    fn padding(&self) -> f64 {
        if self.inner { 0.0 } else { 0.05 }
    }

    fn score(&self) -> f64 {
        self.signed.abs() + self.offset
    }

    fn better_than(&self, other: &Self) -> bool {
        if (self.score() - other.score()).abs() >= ALMOST {
            return self.score() < other.score();
        }
        let (behind, other_behind) = (self.signed < -ALMOST, other.signed < -ALMOST);
        if behind != other_behind {
            return !behind;
        }
        if behind { self.signed > other.signed } else { self.offset < other.offset }
    }
}

fn close_edges(edges: &[Edge], place: P, side: f64) -> Vec<Edge> {
    edges.iter().filter_map(|edge| {
        let signed = edge.normal.dot(place) - edge.normal.dot(edge.begin);
        let length = edge.begin.away(edge.end).max(1e-9);
        let along = P((edge.begin.0 - edge.end.0) / length, (edge.begin.1 - edge.end.1) / length);
        let offset = (along.dot(place) - along.dot(edge.begin)).max(along.dot(edge.end) - along.dot(place));
        (signed.abs() <= SNAP_DISTANCE + side && offset <= SNAP_DISTANCE + side).then_some(Edge { signed, offset: offset.max(0.0), ..*edge })
    }).collect()
}

fn best(edges: &[Edge]) -> Option<Edge> {
    edges.iter().copied().reduce(|best, edge| if edge.better_than(&best) { edge } else { best })
}

/// The pieces of a set of walls.
#[derive(Clone, Debug, Default)]
pub struct WallSet {
    pub tower: String,
    pub gate: String,
    pub fort: String,
    pub long: String,
    pub medium: String,
    pub short: String,
    pub curves: Vec<String>,
    least: f64,
    most: f64,
}

/// A planned wall. Only the first pieces up to the first problem can be built.
#[derive(Clone, Debug, Default)]
pub struct WallPlan {
    pub pieces: Vec<Piece>,
    /// Whether each piece can stand there.
    pub fits: Vec<bool>,
    pub cost: Amounts,
    /// Towers or sites that the wall is attached to.
    pub start: Option<Id>,
    pub end: Option<Id>,
}

impl World {
    /// Direction in which a dock looks out over the water.
    pub fn dock_angle(&self, name: &str, player: u8, place: Vec2) -> Option<Fixed> {
        let kind = self.kinds.ready(name, player)?;
        let half = match kind.footprint? {
            Shape::Square(width, depth) => width.max(depth) / 2,
            Shape::Circle(radius) => radius,
        };
        const POINTS: usize = 16;
        for ring in 1..=4 {
            let wet: Vec<usize> = (0..POINTS).filter(|i| {
                let angle = PI * 2 * (*i as i32) / POINTS as i32;
                let point = place + Vec2::new(Fixed::ZERO, half * ring).rotated(-angle);
                self.ground.height(point) < self.ground.water()
            }).collect();
            if wet.is_empty() {
                continue;
            }
            // The longest run of neighbouring points with water.
            let run = |from: usize| (0..wet.len() - 1).take_while(|j| (wet[(from + j) % wet.len()] + 1) % POINTS == wet[(from + j + 1) % wet.len()]).count();
            let (start, count) = (0..wet.len()).map(|i| (i, run(i))).fold((0, 0), |best, next| if next.1 > best.1 { next } else { best });
            if count != POINTS - 1 {
                let middle = Fixed::int((wet[start] * 2 + count) as i32 % (2 * POINTS as i32)) / 2;
                return Some(-(middle * 2 * PI) / POINTS as i32);
            }
        }
        None
    }

    /// Place and angle of a building that lines up with the edges of its neighbours.
    pub fn snap_to_edges(&self, name: &str, player: u8, place: Vec2, angle: Fixed) -> Option<(Vec2, Fixed)> {
        let kind = self.kinds.ready(name, player)?;
        let Solid::Static(parts) = &kind.obstruction.as_ref()?.solid else { return None };
        let (width, depth) = (number(parts.first()?.1) / 2.0, number(parts.first()?.2) / 2.0);
        let side = width.max(depth);
        let mut edges = Vec::new();
        for id in self.near(place, fixed(side + SNAP_DISTANCE + 60.0), |o| o.kind.motion.is_none() && o.kind.placement.is_some()) {
            let (Some(object), Some(body)) = (self.object(id), self.body(id)) else { continue };
            let Some(Solid::Static(parts)) = object.kind.obstruction.as_ref().map(|o| &o.solid) else { continue };
            if !self.sight.is_explored(player, body.position) {
                continue;
            }
            for (offset, width, depth) in parts {
                let middle = P::of(body.position + offset.rotated(body.angle));
                let angle = number(body.angle);
                let (u, v) = (P(angle.cos(), -angle.sin()), P(angle.sin(), angle.cos()));
                let (w, d) = (number(*width) / 2.0, number(*depth) / 2.0);
                let corner = |x: f64, z: f64| middle.plus(u, x * w).plus(v, z * d);
                let corners = [corner(-1.0, 1.0), corner(1.0, 1.0), corner(1.0, -1.0), corner(-1.0, -1.0)];
                let normals = [v, u, P(-v.0, -v.1), P(-u.0, -u.1)];
                for i in 0..4 {
                    edges.push(Edge { begin: corners[i], end: corners[(i + 1) % 4], normal: normals[i], angle: angle + i as f64 * TAU / 4.0, signed: 0.0, offset: 0.0, inner: false });
                }
            }
        }
        let mut at = P::of(place);
        let base = best(&close_edges(&edges, at, side))?;
        let mut turn = number(angle);
        for quarter in 0..4 {
            let candidate = base.angle + f64::from(quarter) * TAU / 4.0;
            let difference = (candidate - turn).rem_euclid(TAU);
            if difference.min(TAU - difference) < TAU / 8.0 + ALMOST {
                turn = candidate;
                break;
            }
        }
        let forward = P(turn.sin(), turn.cos());
        let (to_base, to_other) = if forward.dot(base.normal).abs() > (TAU / 8.0).cos() { (depth, width) } else { (width, depth) };
        let distance = base.normal.dot(at) - base.normal.dot(base.begin);
        at = at.plus(base.normal, -(distance - to_base - base.padding()));
        let pairs: Vec<Edge> = close_edges(&edges, at, side).into_iter().filter(|e| base.normal.dot(e.normal).abs() <= ALMOST).flat_map(|e| {
            let inside = Edge { begin: e.end, end: e.begin, normal: P(-e.normal.0, -e.normal.1), signed: -e.signed, inner: true, ..e };
            [e, inside]
        }).collect();
        if let Some(second) = best(&pairs) {
            let distance = second.normal.dot(at) - second.normal.dot(second.begin);
            at = at.plus(second.normal, -(distance - to_other - second.padding()));
        }
        Some((at.fixed(), fixed(turn.rem_euclid(TAU))))
    }

    /// Where a building goes when the player points at a place: place, angle and what is wrong with it.
    pub fn suggest(&mut self, name: &str, player: u8, place: Vec2, angle: Fixed, snaps: bool) -> (Vec2, Fixed, Option<&'static str>) {
        let Ok(kind) = self.kinds.of(name, player, &[]) else { return (place, angle, Some("This cannot be built.")) };
        let (mut place, mut angle) = (place, angle);
        if snaps && let Some(snapped) = self.snap_to_edges(name, player, place, angle) {
            (place, angle) = snapped;
        } else if kind.placement.as_ref().is_some_and(|p| p.on_shore) {
            angle = self.dock_angle(name, player, place).unwrap_or(angle);
        }
        let problem = self.placement_problem(&kind, player, place, angle);
        (place, angle, problem)
    }

    pub fn wall_set(&mut self, name: &str) -> Option<WallSet> {
        let node = self.kinds.node(name)?;
        let walls = node.get("WallSet")?;
        let piece = |name: &str| walls.text_at(&format!("Templates/{name}")).unwrap_or("").trim().to_owned();
        Some(WallSet {
            tower: piece("Tower"),
            gate: piece("Gate"),
            fort: piece("Fort"),
            long: piece("WallLong"),
            medium: piece("WallMedium"),
            short: piece("WallShort"),
            curves: piece("WallCurves").split_whitespace().map(str::to_owned).collect(),
            least: walls.get("MinTowerOverlap").map_or(0.05, |n| number(Fixed(n.number()))),
            most: walls.get("MaxTowerOverlap").map_or(0.85, |n| number(Fixed(n.number()))),
        })
    }

    fn piece_length(&mut self, name: &str) -> f64 {
        self.kinds.node(name).and_then(|n| n.get("WallPiece/Length").map(|n| number(Fixed(n.number())))).unwrap_or(0.0)
    }

    /// An own tower that a wall can begin or end at.
    fn tower_at(&self, player: u8, tower: &str, place: Vec2, reach: f64) -> Option<Id> {
        let here = P::of(place);
        let away = |id: &Id| P::of(self.body(*id).unwrap().position).away(here);
        let found = self.near(place, fixed(reach + 1.0), |o| o.owner == player && o.kind.name == tower);
        found.into_iter().filter(|id| away(id) <= reach).min_by(|a, b| away(a).total_cmp(&away(b)))
    }

    /// Plan a wall between two places. Without an end only the first tower is shown.
    pub fn plan_wall(&mut self, set: &WallSet, player: u8, start: Vec2, end: Option<Vec2>, angle: Fixed) -> WallPlan {
        let towers = self.piece_length(&set.tower);
        let mut plan = WallPlan { start: self.tower_at(player, &set.tower, start, towers / 2.0), ..WallPlan::default() };
        let end = end.filter(|e| *e != start);
        plan.end = end.and_then(|e| self.tower_at(player, &set.tower, e, towers / 2.0)).filter(|e| Some(*e) != plan.start);
        let place_of = |world: &Self, tower: Option<Id>, place: Vec2| tower.and_then(|t| world.body(t)).map_or(place, |b| b.position);
        let first = place_of(self, plan.start, start);
        let mut pieces: Vec<Piece> = Vec::new();
        let tower = |place: Vec2, angle: Fixed| Piece { kind: set.tower.clone(), place, angle, is_tower: true };
        let mut last_angle = angle;
        if let Some(end) = end {
            let last = place_of(self, plan.end, end);
            let sizes: Vec<(String, f64)> = [&set.long, &set.medium, &set.short].iter().filter(|n| !n.is_empty()).map(|n| ((*n).clone(), self.piece_length(n))).collect();
            let (from, to) = (P::of(first), P::of(last));
            let length = from.away(to);
            if length > towers && let Some((chosen, rest)) = segments(length, &sizes, set.least, set.most, towers) {
                let direction = P((to.0 - from.0) / length, (to.1 - from.1) / length);
                let turn = fixed(-(direction.1.atan2(direction.0)));
                last_angle = turn;
                let spacing = rest / (2.0 * chosen.len() as f64);
                let mut progress = 0.0;
                for (i, &size) in chosen.iter().enumerate() {
                    let (name, long) = &sizes[size];
                    pieces.push(Piece { kind: name.clone(), place: from.plus(direction, progress + spacing + long / 2.0).fixed(), angle: turn, is_tower: false });
                    if i + 1 < chosen.len() {
                        pieces.push(tower(from.plus(direction, progress + long + 2.0 * spacing).fixed(), turn));
                    }
                    progress += long + 2.0 * spacing;
                }
            }
            if plan.end.is_none() {
                pieces.push(tower(last, last_angle));
            }
        }
        if plan.start.is_none() {
            pieces.insert(0, tower(first, last_angle));
        }
        let mut all_fit = true;
        let count = pieces.len();
        for (i, piece) in pieces.iter().enumerate() {
            let mut groups = [0; 2];
            if i == 0 {
                groups[0] = plan.start.unwrap_or(0);
            }
            if i + 1 == count {
                groups[1] = plan.end.unwrap_or(0);
            }
            let Ok(kind) = self.kinds.of(&piece.kind, player, &[]) else { continue };
            let fits = self.placement_problem_beside(&kind, player, piece.place, piece.angle, groups).is_none();
            all_fit &= fits;
            plan.fits.push(fits);
            if all_fit && let Some(cost) = &kind.cost {
                plan.cost.iter_mut().zip(cost.resources).for_each(|(sum, more)| *sum += more);
            }
        }
        plan.pieces = pieces;
        plan
    }
}

/// Find pieces that cover a length together with the towers between them. Long pieces are preferred.
fn segments(length: f64, sizes: &[(String, f64)], least: f64, most: f64, tower: f64) -> Option<(Vec<usize>, f64)> {
    fn search(length: f64, so_far: f64, sizes: &[(String, f64)], least: f64, most: f64, tower: f64, chosen: &mut Vec<usize>) -> Option<f64> {
        for (i, (_, size)) in sizes.iter().enumerate() {
            chosen.push(i);
            let rest = length - so_far - size;
            let room = chosen.len() as f64 * tower;
            if rest >= (1.0 - 2.0 * most) * room {
                if rest <= (1.0 - 2.0 * least) * room {
                    return Some(rest);
                }
                if let Some(rest) = search(length, so_far + size, sizes, least, most, tower, chosen) {
                    return Some(rest);
                }
            }
            chosen.pop();
        }
        None
    }
    let mut chosen = Vec::new();
    let rest = search(length, 0.0, sizes, least, most, tower, &mut chosen)?;
    Some((chosen, rest))
}
