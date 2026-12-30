//! How units move: they follow their way, turn, speed up, make way for each other and find a way around obstacles.
//!
//! All units are calculated at the same time from the state at the start of the turn, so the result does not depend
//! on the order or the number of threads.
use crate::TURN_MS;
use crate::bits::Bits;
use crate::fixed::{Fixed, PI, Vec2, sin_cos};
use crate::ground::{Ground, Layer, Rect, Use};
use crate::kind::Motion;
use crate::obstacles::{Id, Obstacles, bounds, crosses};
use crate::path::{self, Goal, line_is_free};
use rayon::prelude::*;

const TURN: Fixed = Fixed::fraction(TURN_MS as i32, 1000);
/// Side length of the squares in which units look for neighbours.
const BUCKET: i32 = 20;

// Search for ways around other units.
const SHORT_RANGE_MIN: i32 = 12;
const SHORT_RANGE_MAX: i32 = 56;
const SHORT_RANGE_STEP: i32 = 4;
/// Goals closer than this are reached with a short, precise way.
const LONG_WAY_FROM: Fixed = Fixed::int(16);
/// Targets closer than this are approached in a straight line if nothing is in between.
const DIRECT_RANGE: Fixed = Fixed::int(24);
/// The farther a moving target is away, the less exactly its place matters.
const UNCERTAINTY: i32 = 8;
const IMPERFECT_WAY_TURNS: u8 = 12;
const MAX_FAILURES: u8 = 35;
const VERY_OBSTRUCTED_FROM: u8 = 10;
const BACK_UP_AT: u8 = 10;

/// Units may overlap a little with those that stand, otherwise crowds get stuck too easily.
const UNIT_OVERLAP: Fixed = Fixed::fraction(1, 2);

/// Whoever got stuck this often squeezes through idle people of the own side for a while.
const SQUEEZE_FROM: u8 = 6;
const SQUEEZE_TURNS: u8 = 15;

// Making way for each other.
const PUSH_RADIUS: Fixed = Fixed::fraction(7, 5);
const PUSH_EXTRA_STANDING: Fixed = Fixed::fraction(1, 2);
const PUSH_EXTRA_MOVING: Fixed = Fixed::int(4);
const PUSH_SPREAD_STANDING: Fixed = Fixed::fraction(9, 10);
const PUSH_SPREAD_MOVING: Fixed = Fixed::fraction(2, 5);
const PUSH_MINIMUM: Fixed = Fixed::fraction(1, 5);
const PUSH_CORRECTION: Fixed = Fixed::fraction(5, 7);
const PUSH_MAX_FACTOR: Fixed = Fixed::fraction(5, 2);
const PRESSURE_STRENGTH: Fixed = Fixed::fraction(1, 2);
const PRESSURE_DECAY: Fixed = Fixed::fraction(3, 5);
const MAX_PRESSURE: i32 = 255;

/// What an object looks like for others that want to get close to it.
#[derive(Clone, Copy, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub enum Outline {
    Round(Fixed),
    Square(Rect),
}

#[derive(Clone, Copy, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub enum Aim {
    Place(Vec2),
    Object(Id),
    /// A place in a formation, relative to its leader.
    Offset(Id, Vec2),
}

/// Get into a certain distance of something.
#[derive(Clone, Copy, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Request {
    pub aim: Aim,
    pub min: Fixed,
    /// No limit if missing.
    pub max: Option<Fixed>,
}

/// What a unit learns about its movement.
#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum News {
    Arrived,
    Obstructed,
    VeryObstructed,
    Failed,
}

#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
enum Wanted {
    Long(Goal),
    Short(Goal, bool),
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Mover {
    pub walk_speed: Fixed,
    pub run_multiplier: Fixed,
    pub acceleration: Fixed,
    pub instant_turn_angle: Fixed,
    pub turn_rate: Fixed,
    pub weight: Fixed,
    pub usage: Use,
    /// Factor on the walking speed, for example for charging or fleeing.
    pub multiplier: Fixed,
    pub request: Option<Request>,
    /// Members of the same formation walk through each other.
    pub group: Option<Id>,
    pub in_formation: bool,
    /// Speed at the end of the turn and the average over the turn.
    pub speed: Fixed,
    pub mean_speed: Fixed,
    pub news: Option<News>,
    /// Corners still to pass, the last one is next.
    long: Vec<Vec2>,
    short: Vec<Vec2>,
    wanted: Option<Wanted>,
    failures: u8,
    /// How often the search for a way around others was not wide enough since the unit last got closer.
    widened: u8,
    /// Closest distance to the goal so far.
    closest: Fixed,
    imperfect: u8,
    squeezing: u8,
    pressure: i32,
    // Results of the current turn.
    next: Vec2,
    next_angle: Fixed,
    next_speed: Fixed,
    obstructed: bool,
    straight: bool,
}

impl Mover {
    /// Corners of the way around buildings and of the detour around others, the last ones are next.
    pub fn ways(&self) -> (&[Vec2], &[Vec2]) {
        (&self.long, &self.short)
    }

    /// Take over changed values without losing the way.
    pub fn change(&mut self, motion: &Motion) {
        self.walk_speed = motion.walk_speed;
        self.run_multiplier = motion.run_multiplier;
        self.acceleration = motion.acceleration;
        self.turn_rate = motion.turn_rate;
        self.weight = motion.weight;
        self.instant_turn_angle = motion.instant_turn_angle;
    }

    pub fn new(motion: &Motion) -> Self {
        Self {
            walk_speed: motion.walk_speed,
            run_multiplier: motion.run_multiplier,
            acceleration: motion.acceleration,
            instant_turn_angle: motion.instant_turn_angle,
            turn_rate: motion.turn_rate,
            weight: motion.weight,
            usage: Use::Walk(motion.passability),
            multiplier: Fixed::ONE,
            request: None,
            group: None,
            in_formation: false,
            speed: Fixed::ZERO,
            mean_speed: Fixed::ZERO,
            news: None,
            long: Vec::new(),
            short: Vec::new(),
            wanted: None,
            failures: 0,
            widened: 0,
            closest: Fixed(i32::MAX),
            imperfect: 0,
            squeezing: 0,
            pressure: 0,
            next: Vec2::ZERO,
            next_angle: Fixed::ZERO,
            next_speed: Fixed::ZERO,
            obstructed: false,
            straight: false,
        }
    }

    /// Where the unit will probably be after some time if it follows its way.
    pub fn future(&self, from: Vec2, seconds: Fixed) -> Vec2 {
        let (mut place, mut left) = (from, self.speed.max(self.mean_speed) * seconds);
        for corner in self.short.iter().rev().chain(self.long.iter().rev()) {
            let way = *corner - place;
            let length = way.length();
            if length >= left {
                return place + if length > Fixed::ZERO { way.with_length(left) } else { Vec2::ZERO };
            }
            left -= length;
            place = *corner;
        }
        place
    }

    fn search_range(&self) -> i32 {
        let after_failures = SHORT_RANGE_MIN + SHORT_RANGE_STEP * i32::from(self.failures.saturating_sub(1));
        after_failures.max(SHORT_RANGE_MIN << self.widened.min(3)).min(SHORT_RANGE_MAX)
    }

    /// From time to time try the other kind of search, in case this one leads into a dead end.
    fn alternates(&self) -> bool {
        self.failures >= 3 && (self.failures - 3).is_multiple_of(6)
    }

    /// Count a failed movement; true if the unit gives up.
    fn fails(&mut self) -> bool {
        self.failures += 1;
        if self.failures >= MAX_FAILURES {
            self.failures = 0;
            self.news = Some(News::Failed);
            return true;
        }
        false
    }

    fn report_obstruction(&mut self) {
        self.news = Some(if self.failures >= VERY_OBSTRUCTED_FROM { News::VeryObstructed } else { News::Obstructed });
    }
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Body {
    pub position: Vec2,
    pub previous: Vec2,
    pub angle: Fixed,
    pub previous_angle: Fixed,
    pub outline: Outline,
    /// Units that stand still are in the way of others.
    pub blocks: bool,
    pub owner: u8,
    /// Has nothing to do and steps aside for others of the same side.
    pub idle: bool,
    /// Inside of something else and not in the world.
    pub away: bool,
    /// Stands on a turret: can be seen, but neither walks nor gets in the way.
    pub fixed: bool,
    pub mover: Option<Mover>,
}

impl Body {
    fn clearance(&self) -> Fixed {
        match self.outline {
            Outline::Round(radius) => radius,
            Outline::Square(_) => Fixed::ZERO,
        }
    }

    /// Set a new destination.
    pub fn go(&mut self, request: Request) {
        if let Some(mover) = &mut self.mover {
            mover.request = Some(request);
            mover.failures = 0;
            mover.widened = 0;
            mover.squeezing = 0;
            mover.closest = Fixed(i32::MAX);
            mover.imperfect = 0;
            mover.news = None;
            mover.long.clear();
            mover.short.clear();
            mover.wanted = None;
        }
    }

    pub fn stop(&mut self) {
        if let Some(mover) = &mut self.mover {
            mover.request = None;
            mover.news = None;
            mover.wanted = None;
            mover.long.clear();
            mover.short.clear();
        }
    }

    pub fn face(&mut self, place: Vec2) {
        if place != self.position {
            self.angle = (place - self.position).angle();
        }
    }

    /// Put the body somewhere else at once.
    pub fn place(&mut self, position: Vec2) {
        (self.position, self.previous) = (position, position);
        if let Outline::Square(rect) = &mut self.outline {
            rect.center = position;
        }
    }
}

/// Distance between two outlines, zero if they overlap.
pub fn distance(a: Outline, a_at: Vec2, b: Outline, b_at: Vec2) -> Fixed {
    let apart = match (a, b) {
        (Outline::Round(ra), Outline::Round(rb)) => (a_at - b_at).length() - ra - rb,
        (Outline::Square(rect), Outline::Round(r)) => Rect { center: a_at, ..rect }.distance(b_at) - r,
        (Outline::Round(r), Outline::Square(rect)) => Rect { center: b_at, ..rect }.distance(a_at) - r,
        (Outline::Square(ra), Outline::Square(rb)) => Rect { center: a_at, ..ra }.distance_to(&Rect { center: b_at, ..rb }),
    };
    apart.max(Fixed::ZERO)
}

fn in_range(distance: Fixed, min: Fixed, max: Option<Fixed>) -> bool {
    let tolerance = Fixed(6);
    max.is_none_or(|max| distance <= max + tolerance) && distance >= min - tolerance
}

/// What others can see of a body while everybody moves.
#[derive(Clone, Copy)]
struct Mark {
    exists: bool,
    position: Vec2,
    previous: Vec2,
    angle: Fixed,
    outline: Outline,
    blocks: bool,
    /// Wants to get somewhere.
    moving: bool,
    squeezing: bool,
    idle: bool,
    owner: u8,
    group: Option<Id>,
    weight: Fixed,
}

impl Mark {
    const NONE: Self = Self { exists: false, position: Vec2::ZERO, previous: Vec2::ZERO, angle: Fixed::ZERO, outline: Outline::Round(Fixed::ZERO), blocks: false, moving: false, squeezing: false, idle: false, owner: 0, group: None, weight: Fixed::ONE };

    fn clearance(&self) -> Fixed {
        if let Outline::Round(radius) = self.outline { radius } else { Fixed::ZERO }
    }
}

struct Around<'a> {
    ground: &'a Ground,
    obstacles: &'a Obstacles,
    marks: Vec<Mark>,
    per_side: i32,
    /// Units per bucket: `members[starts[b]..starts[b + 1]]`.
    starts: Vec<u32>,
    members: Vec<Id>,
}

impl<'a> Around<'a> {
    fn new(bodies: &[Option<Body>], ground: &'a Ground, obstacles: &'a Obstacles) -> Self {
        let marks: Vec<Mark> = bodies
            .par_iter()
            .map(|body| {
                let Some(body) = body.as_ref().filter(|b| !b.away) else { return Mark::NONE };
                let mover = body.mover.as_ref();
                Mark { exists: true, position: body.position, previous: body.previous, angle: body.angle, outline: body.outline, blocks: body.blocks && mover.is_some() && !body.fixed, moving: mover.is_some_and(|m| m.request.is_some()), squeezing: mover.is_some_and(|m| m.squeezing > 0 && m.request.is_some()), idle: body.idle, owner: body.owner, group: mover.and_then(|m| m.group), weight: mover.map_or(Fixed::ONE, |m| m.weight) }
            })
            .collect();
        let per_side = ground.side() / BUCKET + 1;
        let mut around = Self { ground, obstacles, marks, per_side, starts: Vec::new(), members: Vec::new() };
        around.sort();
        around
    }

    fn bucket(&self, p: Vec2) -> (i32, i32) {
        ((p.x.floor() / BUCKET).clamp(0, self.per_side - 1), (p.z.floor() / BUCKET).clamp(0, self.per_side - 1))
    }

    fn sort(&mut self) {
        let buckets: Vec<Option<usize>> = self.marks.iter().map(|m| (m.exists && m.blocks).then(|| self.bucket(m.position)).map(|(x, z)| (z * self.per_side + x) as usize)).collect();
        self.starts = vec![0; (self.per_side * self.per_side) as usize + 1];
        for b in buckets.iter().flatten() {
            self.starts[b + 1] += 1;
        }
        for b in 1..self.starts.len() {
            self.starts[b] += self.starts[b - 1];
        }
        let mut cursor = self.starts.clone();
        self.members = vec![0; *self.starts.last().unwrap() as usize];
        for (id, b) in buckets.iter().enumerate() {
            if let Some(b) = *b {
                self.members[cursor[b] as usize] = id as Id;
                cursor[b] += 1;
            }
        }
    }

    fn units(&self, from: (i32, i32), to: (i32, i32)) -> impl Iterator<Item = (Id, &Mark)> {
        let n = self.per_side;
        let inside = move |at: i32| at.clamp(0, n - 1);
        (inside(from.1)..=inside(to.1)).flat_map(move |z| {
            let row = z * n;
            &self.members[self.starts[(row + inside(from.0)) as usize] as usize..self.starts[(row + inside(to.0).max(inside(from.0))) as usize + 1] as usize]
        }).map(|&id| (id, &self.marks[id as usize]))
    }

    fn units_in(&self, (x0, z0, x1, z1): (i32, i32, i32, i32)) -> impl Iterator<Item = (Id, &Mark)> {
        // Units stick out of their bucket by at most their radius.
        self.units(((x0 - 10).max(0) / BUCKET, (z0 - 10).max(0) / BUCKET), ((x1 + 10).max(0) / BUCKET, (z1 + 10).max(0) / BUCKET))
    }

    fn is_in_the_way(&self, me: Id, group: Option<Id>, id: Id, other: &Mark) -> bool {
        id != me && !other.moving && (group.is_none() || other.group != group) && !self.steps_aside(id, me)
    }

    /// Whether somebody idle lets another unit through.
    fn steps_aside(&self, idle: Id, squeezing: Id) -> bool {
        let (idle, squeezing) = (&self.marks[idle as usize], &self.marks[squeezing as usize]);
        squeezing.squeezing && idle.idle && !idle.moving && idle.owner == squeezing.owner
    }

    /// Units that stand on the line; those that are walking make way by themselves.
    fn units_block(&self, me: Id, group: Option<Id>, from: Vec2, to: Vec2, clearance: Fixed, ignored: Option<Id>) -> bool {
        self.units_in(bounds(from, to, clearance)).any(|(id, other)| {
            let reach = other.clearance() + clearance - UNIT_OVERLAP;
            Some(id) != ignored && self.is_in_the_way(me, group, id, other) && crosses(from - other.position, to - other.position, Vec2::new(reach, reach))
        })
    }

    fn free(&self, me: Id, mover: &Mover, from: Vec2, to: Vec2, clearance: Fixed) -> bool {
        let ignored = match mover.request {
            Some(Request { aim: Aim::Object(id), .. }) => Some(id),
            _ => None,
        };
        let natural = self.ground.layer(mover.usage).natural();
        // Whoever got onto forbidden ground may leave it.
        let on_ground = natural.get(from.x.floor(), from.z.floor()) || line_is_free(natural, from, to);
        on_ground && !self.obstacles.block(from, to, clearance, ignored) && !self.units_block(me, mover.group, from, to, clearance, ignored)
    }

    /// Where the target is; `ahead` guesses where it will be after this turn.
    fn target(&self, aim: Aim, ahead: bool) -> Option<(Vec2, Outline)> {
        match aim {
            Aim::Place(p) => Some((p, Outline::Round(Fixed::ZERO))),
            Aim::Object(id) => {
                let mark = self.marks.get(id as usize).filter(|m| m.exists)?;
                let guess = if ahead && mark.moving { mark.position - mark.previous } else { Vec2::ZERO };
                Some((mark.position + guess, mark.outline))
            }
            Aim::Offset(leader, offset) => {
                let mark = self.marks.get(leader as usize).filter(|m| m.exists)?;
                Some((mark.position + offset.rotated(mark.angle), Outline::Round(Fixed::ZERO)))
            }
        }
    }

    fn arrived(&self, body: &Body, request: &Request) -> bool {
        let Some((at, outline)) = self.target(request.aim, false) else { return false };
        match request.aim {
            Aim::Offset(leader, _) => !self.marks[leader as usize].moving && at == body.position,
            _ => in_range(distance(body.outline, body.position, outline, at), request.min, request.max),
        }
    }

    /// The area to go to so that the target is in range.
    fn goal(&self, body: &Body, request: &Request) -> Option<Goal> {
        let (at, outline) = self.target(request.aim, true)?;
        let own = body.clearance();
        let ranged = request.min > Fixed::ZERO || request.max.is_some_and(|m| m > Fixed::ZERO);
        let apart = distance(body.outline, body.position, outline, at);
        // Distances are measured between outlines, and rectangles have corners: aim a bit closer than necessary.
        let close = |max: Fixed| (max * 2 / 3).max(own + Fixed::ONE / 4);
        let far = |min: Fixed| min + own * 3 / 2;
        Some(match outline {
            Outline::Round(radius) if radius > Fixed::ZERO || ranged => match request.max {
                _ if apart < request.min => Goal::Beyond(at, radius + far(request.min)),
                Some(max) if apart > max => Goal::Within(at, radius + if max > radius * 3 { max } else { close(max) }),
                _ => Goal::Point(body.position),
            },
            Outline::Round(_) => Goal::Point(at),
            Outline::Square(rect) => {
                let rect = Rect { center: at, ..rect };
                let around = rect.half.length();
                match request.max {
                    _ if apart < request.min && request.min > around * 3 => Goal::Beyond(at, around + far(request.min)),
                    _ if apart < request.min => Goal::Outside(rect, far(request.min)),
                    Some(max) if apart > max && max > around * 3 => Goal::Within(at, rect.half.x.min(rect.half.z) + max),
                    Some(max) if apart > max => Goal::Near(rect, close(max)),
                    _ => Goal::Point(body.position),
                }
            }
        })
    }

    /// If the target is close and nothing is in between, the place to walk to directly.
    fn straight(&self, me: Id, body: &Body, mover: &Mover) -> Option<Vec2> {
        if !mover.in_formation && !mover.short.is_empty() {
            return None;
        }
        let to = self.goal(body, mover.request.as_ref()?)?.nearest(body.position);
        ((to - body.position).length() <= DIRECT_RANGE && self.free(me, mover, body.position, to, body.clearance())).then_some(to)
    }

    /// Whether the end of the current way is no longer good enough.
    fn needs_new_way(&self, body: &Body, mover: &Mover) -> bool {
        let Some(request) = &mover.request else { return false };
        if mover.imperfect > 0 && !(mover.long.is_empty() && mover.short.is_empty()) || self.arrived(body, request) {
            return false;
        }
        let Some((at, outline)) = self.target(request.aim, true) else { return false };
        let end = mover.long.first().or(mover.short.first()).copied().unwrap_or(body.position);
        let slack = (body.position - at).length() / UNCERTAINTY;
        !in_range(distance(body.outline, end, outline, at), (request.min - slack).max(Fixed::ZERO), request.max.map(|m| m + slack))
    }

    fn plan(&self, me: Id, body: &Body, mover: &mut Mover, goal: Goal) {
        if !mover.alternates() && self.straight(me, body, mover).is_some() {
            // Probably walks straight next turn; a long way is prepared in case that fails.
            mover.short.clear();
            mover.wanted = Some(Wanted::Long(goal));
            return;
        }
        let near = goal.distance(body.position) < LONG_WAY_FROM;
        if near != mover.alternates() {
            mover.long.clear();
            mover.wanted = Some(Wanted::Short(goal, true));
        } else {
            mover.short.clear();
            mover.wanted = Some(Wanted::Long(goal));
        }
    }

    /// Search the way that the unit asked for.
    fn serve(&self, me: Id, body: &Body, mover: &mut Mover) {
        if mover.request.is_some() && mover.wanted.is_none() && mover.long.is_empty() && mover.short.is_empty() && mover.failures == 0 {
            let request = mover.request.unwrap();
            if self.arrived(body, &request) {
                return;
            }
            match self.goal(body, &request) {
                Some(goal) => self.plan(me, body, mover, goal),
                None => return,
            }
        }
        let Some(wanted) = mover.wanted.take() else { return };
        let long = matches!(wanted, Wanted::Long(_));
        let towards_goal = long || mover.long.is_empty();
        let way = match wanted {
            Wanted::Long(goal) => path::find(self.ground.layer(mover.usage), body.position, &goal),
            Wanted::Short(goal, extend) => self.short_way(me, body, mover, goal, extend),
        };
        let useless = match wanted {
            _ if way.is_empty() => true,
            Wanted::Long(goal) => goal.distance(body.position) <= goal.distance(way[0]),
            Wanted::Short(goal, _) => {
                let left = goal.distance(way[0]);
                if left > Fixed::ONE {
                    // The way ends too early: look farther around next time.
                    mover.widened = mover.widened.saturating_add(1);
                }
                goal.distance(body.position) <= left + Fixed::ONE / 2 && left > Fixed::ONE / 2
            }
        };
        if useless {
            // The precise search may still find a way where the coarse one does not.
            if long && towards_goal && mover.long.is_empty() && let Some(request) = &mover.request && let Some((at, _)) = self.target(request.aim, true) {
                mover.failures = mover.failures.max(MAX_FAILURES - 2);
                mover.long.push(at);
            }
            return;
        }
        if long {
            mover.long = way;
            // Skip a first corner that is very close, turning towards it would only cost time.
            if let [.., second, first] = mover.long[..] && (first - body.position).length() <= Fixed::int(4) && self.free(me, mover, body.position, second, body.clearance()) {
                mover.long.pop();
            }
        } else {
            mover.short = way;
        }
        mover.imperfect = 0;
        if towards_goal && self.needs_new_way(body, mover) {
            // This does not get into range, so the target is probably out of reach. Do not search again every turn.
            if !mover.fails() {
                mover.report_obstruction();
            }
            mover.imperfect = IMPERFECT_WAY_TURNS;
        }
    }

    /// Precise way around standing units and buildings nearby, on cells of half a unit.
    fn short_way(&self, me: Id, body: &Body, mover: &Mover, goal: Goal, extend: bool) -> Vec<Vec2> {
        let mut range = mover.search_range();
        if extend {
            range = range.max((goal.distance(body.position) + Fixed::ONE).floor() + 1).min(SHORT_RANGE_MAX);
        }
        let corner = Vec2::new(Fixed::int(body.position.x.floor() - range), Fixed::int(body.position.z.floor() - range));
        let size = range * 4 + 2;
        let mut blocked = Bits::new(size);
        let ignored = if let Some(Request { aim: Aim::Object(id), .. }) = mover.request { Some(id) } else { None };
        let center = |x: i32, z: i32| corner + Vec2::new(Fixed::fraction(2 * x + 1, 4), Fixed::fraction(2 * z + 1, 4));
        let cell = |p: Vec2| (((p.x - corner.x) * 2).floor(), ((p.z - corner.z) * 2).floor());
        let natural = self.ground.layer(mover.usage).natural();
        for z in 0..size {
            for x in 0..size {
                let rim = x == 0 || z == 0 || x == size - 1 || z == size - 1;
                if rim || natural.get(corner.x.floor() + x / 2, corner.z.floor() + z / 2) {
                    blocked.set(x, z, true);
                }
            }
        }
        // Lines may cross free cells anywhere, so keep half a diagonal of a cell away.
        let margin = body.clearance() + Fixed::fraction(3, 8);
        let area = (corner.x.floor(), corner.z.floor(), corner.x.floor() + size / 2, corner.z.floor() + size / 2);
        let mut draw = |rect: Rect, margin: Fixed| {
            let (x0, z0, x1, z1) = rect.cells(margin);
            let ((x0, z0), (x1, z1)) = (cell(Vec2::new(Fixed::int(x0), Fixed::int(z0))), cell(Vec2::new(Fixed::int(x1), Fixed::int(z1))));
            for z in z0.max(0)..z1.min(size) {
                for x in x0.max(0)..x1.min(size) {
                    let p = rect.local(center(x, z));
                    if p.x.0.abs() <= (rect.half.x + margin).0 && p.z.0.abs() <= (rect.half.z + margin).0 {
                        blocked.set(x, z, true);
                    }
                }
            }
        };
        for standing in self.obstacles.around(area).filter(|s| s.blocks_movement) {
            draw(standing.obstacle.rect, margin);
        }
        for (id, other) in self.units_in(area) {
            if Some(id) != ignored && self.is_in_the_way(me, mover.group, id, other) {
                let half = other.clearance() - UNIT_OVERLAP;
                draw(Rect { center: other.position, u: Vec2::new(Fixed::ONE, Fixed::ZERO), v: Vec2::new(Fixed::ZERO, Fixed::ONE), half: Vec2::new(half, half) }, margin);
            }
        }
        let layer = Layer::from_blocked(blocked);
        let scaled = |p: Vec2| (p - corner) * 2;
        // In a crowd the own cell can be blocked: start at the closest free one that can really be walked to.
        let here = cell(body.position);
        let reachable = |&(x, z): &(i32, i32)| !layer.blocked.get(x, z) && self.free(me, mover, body.position, center(x, z), body.clearance());
        let nearby = || {
            let mut cells: Vec<(i32, i32)> = (-8..=8).flat_map(|z| (-8..=8).map(move |x| (here.0 + x, here.1 + z))).filter(reachable).collect();
            cells.sort_by_key(|(x, z)| ((x - here.0).pow(2) + (z - here.1).pow(2), *z, *x));
            cells.first().copied()
        };
        let start = if !layer.blocked.get(here.0, here.1) { Some(here) } else { nearby().or_else(|| layer.regions.nearest(scaled(body.position), None)) };
        let Some(start) = start else { return Vec::new() };
        let region = layer.regions.of(start.0, start.1);
        let Some((target, end)) = goal.end(&layer.regions, region, body.position, scaled, |(x, z)| center(x, z)) else { return Vec::new() };
        let Some((way, _)) = path::cells(&layer, start, end) else { return Vec::new() };
        let mut corners: Vec<Vec2> = way.iter().map(|&(x, z)| center(x, z)).collect();
        corners[0] = target;
        if cell(body.position) == start {
            *corners.last_mut().unwrap() = body.position;
        }
        let last = corners.len() - 1;
        let mut straight = vec![corners[0]];
        for k in 1..corners.len() {
            let kept = *straight.last().unwrap();
            if k < last && !line_is_free(&layer.blocked, scaled(kept), scaled(corners[k + 1])) {
                straight.push(corners[k]);
            }
        }
        if corners[last] != body.position && last > 0 {
            straight.push(corners[last]);
        }
        straight
    }

    /// Follow the way for one turn.
    fn walk(&self, me: Id, body: &Body, mover: &mut Mover) {
        (mover.next, mover.next_angle, mover.next_speed) = (body.position, body.angle, mover.speed);
        (mover.obstructed, mover.straight) = (false, false);
        if mover.request.is_none() {
            mover.next_speed = Fixed::ZERO;
            return;
        }
        if let Some(to) = self.straight(me, body, mover) {
            mover.long.clear();
            mover.short = vec![to];
            mover.straight = true;
        }
        if mover.short.is_empty() && mover.long.is_empty() {
            mover.obstructed = true;
            return;
        }
        let mut top = mover.walk_speed * mover.multiplier;
        if mover.in_formation {
            top = top * mover.run_multiplier;
        }
        if mover.pressure > 10 {
            // The crowd slows down, but never to a stop.
            let most = MAX_PRESSURE - 90;
            let left = most - (mover.pressure - 10).min(most);
            top = (top * left / most).max(mover.walk_speed.min(Fixed::fraction(3, 2)));
        }
        let (mut at, mut angle, mut speed, mut time) = (body.position, body.angle, mover.speed, TURN);
        while time > Fixed::ZERO {
            let Some(&to) = mover.short.last().or(mover.long.last()) else { break };
            let ahead = to - at;
            if mover.turn_rate > Fixed::ZERO && ahead != Vec2::ZERO {
                let wanted = ahead.angle();
                let mut turn = wanted - angle;
                while turn > PI {
                    turn -= PI * 2;
                }
                while turn < -PI {
                    turn += PI * 2;
                }
                let size = Fixed(turn.0.abs());
                if size > mover.instant_turn_angle {
                    // Stand still while turning this far.
                    speed = Fixed::ZERO;
                    let most = mover.turn_rate * time;
                    if size - mover.instant_turn_angle > most {
                        angle += if turn > Fixed::ZERO { most } else { -most };
                        break;
                    }
                    time = most.min(most - size + mover.instant_turn_angle) / mover.turn_rate;
                } else {
                    speed = speed * sin_cos(turn).1.max(Fixed::ZERO);
                }
                angle = wanted;
            }
            let speeding = time.min((top - speed).max(Fixed::ZERO) / mover.acceleration);
            speed = speed.min(top);
            let speeding_way = speed * speeding + speeding * speeding * mover.acceleration / 2;
            let reach = speeding_way + top * (time - speeding);
            let length = ahead.length();
            let arrives = length <= reach;
            let next = if arrives { to } else { at + ahead.with_length(reach) };
            if !self.free(me, mover, at, next, body.clearance()) {
                mover.obstructed = true;
                break;
            }
            at = next;
            if !arrives {
                speed = top.min(speed + mover.acceleration * time);
                break;
            }
            if length <= speeding_way {
                let square = i64::from(speed.0).pow(2) + 2 * i64::from(length.0) * i64::from(mover.acceleration.0);
                let needed = (Fixed((square as u64).isqrt() as i32) - speed) / mover.acceleration;
                time -= needed;
                speed += mover.acceleration * needed;
            } else {
                time -= speeding + (length - speeding_way) / top.max(Fixed(1));
                speed = top;
            }
            if mover.short.pop().is_none() {
                mover.long.pop();
            }
        }
        // Keep the angle between a half turn to the left and to the right.
        if angle > PI {
            angle -= PI * 2;
        } else if angle < -PI {
            angle += PI * 2;
        }
        (mover.next, mover.next_angle, mover.next_speed) = (at, angle, speed);
    }

    /// Sum of all pushes from units nearby. `next` holds the positions after walking.
    fn push(&self, me: Id, next: &[Vec2]) -> (Vec2, i32, bool) {
        let mark = &self.marks[me as usize];
        let (mut push, mut pressure, mut touched) = (Vec2::ZERO, 0, false);
        let (x, z) = self.bucket(mark.position);
        let (a, a0) = (next[me as usize], mark.position);
        for (id, other) in self.units((x - 1, z - 1), (x + 1, z + 1)) {
            if id == me {
                continue;
            }
            let same_group = mark.group.is_some() && mark.group == other.group;
            // Walking units push walking ones and standing units push standing ones; walking around those that stand
            // is the task of the path search.
            if !same_group && mark.moving != other.moving && !self.steps_aside(me, id) {
                continue;
            }
            let moving = mark.moving && !same_group;
            let mut most = (mark.clearance() + other.clearance()) * PUSH_CORRECTION;
            if !same_group {
                most = most * PUSH_RADIUS + if moving { PUSH_EXTRA_MOVING } else { PUSH_EXTRA_STANDING };
            }
            let (b, b0) = (next[id as usize], other.position);
            // The average place during the turn.
            let mut apart = (a + a0 - b - b0).scaled(1, 2);
            if apart.x.0.abs() > most.0 || apart.z.0.abs() > most.0 || apart.length() > most {
                continue;
            }
            let full = most * if moving { PUSH_SPREAD_MOVING } else { PUSH_SPREAD_STANDING };
            let mut length = apart.length();
            let (before, after) = (a0 - b0, a - b);
            if !same_group && after.dot(before) < Fixed::fraction(-1, 10) {
                // They crossed each other: step aside, always to the same side for both.
                let way = after - before;
                let side = Vec2::new(-way.z, way.x);
                apart = if apart.dot(side) < Fixed::ZERO { Vec2::ZERO - side } else { side }.with_length(Fixed::int(3));
                length = Fixed::ZERO;
            } else if length <= Fixed(10) {
                // Exactly on the same place: part in a direction that depends on the units.
                let sign = Fixed::int(if me < id { 1 } else { -1 });
                apart = if (me ^ id) & 1 == 0 { Vec2::new(sign, Fixed::ZERO) } else { Vec2::new(Fixed::ZERO, sign) };
                length = Fixed(10);
            } else {
                apart = apart.with_length(Fixed::ONE);
            }
            let factor = if most <= full || length < full / 2 { PUSH_MAX_FACTOR } else { ((most - length) / (most - full)).clamp(Fixed::ZERO, PUSH_MAX_FACTOR) };
            // Heavy units push light ones more than the other way round.
            let time = TURN / 2;
            let strength = other.weight.mul_div(time, mark.weight).min(time * 4) * factor;
            push = push + Vec2::new(apart.x * strength, apart.z * strength);
            pressure += ((Fixed::int(2) + (factor - Fixed::fraction(2, 3)) * 5) * PRESSURE_STRENGTH).floor().max(0);
            touched = true;
        }
        (push, pressure, touched)
    }

    /// Apply the push, take over the new position and decide what to do about obstacles.
    fn finish(&self, me: Id, body: &mut Body, next: &[Vec2]) {
        let Some(mut mover) = body.mover.take() else { return };
        let start = body.position;
        let (mut push, pressure, touched) = if body.blocks { self.push(me, next) } else { (Vec2::ZERO, 0, false) };
        mover.pressure = ((PRESSURE_DECAY * mover.pressure).floor() + pressure).min(MAX_PRESSURE);
        let mut at = mover.next;
        if touched && push.length() > PUSH_MINIMUM {
            if at != start && (at - start).dot(at + push - start) < Fixed::ONE / 2 && mover.pressure > 30 {
                mover.obstructed = true;
                mover.pressure = mover.pressure.max(80);
            }
            push = push.scaled(MAX_PRESSURE - mover.pressure.min(160), MAX_PRESSURE);
            if self.free(me, &mover, at, at + push, body.clearance()) {
                at = at + push;
            } else {
                mover.obstructed = true;
                mover.straight = false;
            }
        }
        body.previous = start;
        body.previous_angle = body.angle;
        body.position = at;
        body.angle = mover.next_angle;
        let moved = at != start;
        mover.mean_speed = (at - start).length() / TURN;
        mover.speed = if moved { mover.next_speed } else { Fixed::ZERO };
        if mover.request.is_some() {
            self.decide(me, body, &mut mover, moved);
        }
        body.mover = Some(mover);
    }

    fn decide(&self, me: Id, body: &Body, mover: &mut Mover, moved: bool) {
        let Some(goal) = mover.request.and_then(|request| self.goal(body, &request)) else { return };
        mover.squeezing = mover.squeezing.saturating_sub(1);
        if mover.obstructed {
            if mover.failures >= SQUEEZE_FROM {
                mover.squeezing = SQUEEZE_TURNS;
            }
            if (!moved || mover.failures < 2) && !mover.fails() && mover.failures >= 2 {
                mover.report_obstruction();
            }
            self.evade(me, body, mover, goal);
            return;
        }
        if moved {
            mover.failures = 0;
        }
        let left = goal.distance(body.position);
        if left < mover.closest - Fixed::int(2) {
            mover.closest = left;
            mover.widened = 0;
        }
        let new_way = self.needs_new_way(body, mover);
        if !new_way && mover.short.is_empty() && let Some(&corner) = mover.long.last() {
            let ignored = if let Some(Request { aim: Aim::Object(id), .. }) = mover.request { Some(id) } else { None };
            if self.units_block(me, mover.group, body.position, corner, body.clearance(), ignored) {
                // Somebody stands in the way: walk around them, towards the corner after the next one.
                if mover.long.len() > 1 {
                    mover.long.pop();
                    mover.wanted = Some(Wanted::Short(Goal::Within(*mover.long.last().unwrap(), Fixed::int(2)), false));
                } else {
                    mover.wanted = Some(Wanted::Short(goal, false));
                }
            }
        }
        if mover.straight {
            mover.short.clear();
        } else if new_way {
            self.plan(me, body, mover, goal);
        } else {
            mover.imperfect = mover.imperfect.saturating_sub(1);
        }
    }

    /// Something is in the way: find a way around it.
    fn evade(&self, me: Id, body: &Body, mover: &mut Mover, goal: Goal) {
        if goal.distance(body.position) >= LONG_WAY_FROM {
            if mover.failures == BACK_UP_AT && let Some(&next) = mover.short.last() {
                mover.short.push(body.position + (body.position - next).with_length(Fixed::ONE));
                return;
            }
            let skip = Fixed::int((mover.search_range() / 3).max(8));
            if mover.long.len() > 1 && (body.position - *mover.long.last().unwrap()).length() < skip {
                mover.long.pop();
            } else if mover.alternates() {
                mover.wanted = Some(Wanted::Long(goal));
                return;
            }
            if let Some(&corner) = mover.long.last() {
                let radius = (skip / 3).clamp(Fixed::int(4), Fixed::int(12));
                mover.wanted = Some(Wanted::Short(Goal::Within(corner, radius), false));
                return;
            }
        }
        self.plan(me, body, mover, goal);
    }
}

fn for_each_mover(bodies: &mut [Option<Body>], action: impl Fn(Id, &Body, &mut Mover) + Sync) {
    bodies.par_iter_mut().enumerate().with_min_len(32).for_each(|(id, body)| {
        if let Some(body) = body && !body.away && !body.fixed && let Some(mut mover) = body.mover.take() {
            action(id as Id, body, &mut mover);
            body.mover = Some(mover);
        }
    });
}

/// Tell units whether they reached their destination. Happens before they decide what to do this turn.
pub fn announce(bodies: &mut [Option<Body>], ground: &Ground, obstacles: &Obstacles) {
    let around = Around::new(bodies, ground, obstacles);
    for_each_mover(bodies, |_, body, mover| {
        if let Some(request) = &mover.request {
            if around.arrived(body, request) {
                mover.news = Some(News::Arrived);
            } else if around.target(request.aim, false).is_none() {
                mover.long.clear();
                mover.short.clear();
                mover.news = Some(News::Failed);
            }
        }
    });
}

/// Move all units by one turn.
pub fn step(bodies: &mut [Option<Body>], ground: &Ground, obstacles: &Obstacles) {
    let around = Around::new(bodies, ground, obstacles);
    for_each_mover(bodies, |id, body, mover| {
        around.serve(id, body, mover);
        around.walk(id, body, mover);
    });
    let next: Vec<Vec2> = bodies.par_iter().map(|b| b.as_ref().map_or(Vec2::ZERO, |b| b.mover.as_ref().filter(|_| !b.away && !b.fixed).map_or(b.position, |m| m.next))).collect();
    bodies.par_iter_mut().enumerate().with_min_len(32).for_each(|(id, body)| {
        if let Some(body) = body && !body.away && !body.fixed {
            around.finish(id as Id, body, &next);
        }
    });
    let around = Around::new(bodies, ground, obstacles);
    for_each_mover(bodies, |id, body, mover| {
        if mover.wanted.is_some() {
            around.serve(id, body, mover);
        }
    });
}
