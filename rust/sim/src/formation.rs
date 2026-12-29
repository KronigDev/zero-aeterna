//! Groups that march in order. An invisible leader follows the orders, and everybody keeps a place relative to them.
use crate::fixed::{Fixed, PI, Vec2};
use crate::behaviour::Route;
use crate::kind::{Array, Filling, Figure, Shape, Word};
use crate::motion::{Aim, News, Outline, Request};
use crate::obstacles::Id;
use crate::work::{Next, Order, SECOND, Stage, Task};
use crate::world::World;

pub const NO_FORMATION: &str = "special/formations/null";
/// On longer ways people march in a narrow column.
const COLUMN_FROM: Fixed = Fixed::int(128);
const COLUMN_WIDTH: usize = 3;
/// People farther apart than this get separate groups, which unite when they meet.
const SEPARATION: Fixed = Fixed::int(60);
const REST_INTERVAL: u64 = 2 * SECOND;
const SCATTER_TIME: u64 = 3 * SECOND;

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Member {
    pub id: Id,
    offset: Vec2,
    /// Place in the order, counted from 1.
    pub row: usize,
    pub column: usize,
    finished: bool,
}

#[derive(Clone, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct Formation {
    pub members: Vec<Member>,
    pub columnar: bool,
    pub combat: bool,
    /// Whether the places are still right.
    ready: bool,
    rearranges: bool,
    pub rows: usize,
    pub columns: Vec<usize>,
    size: Vec2,
    twins: Vec<Id>,
    next_rest: u64,
    next_shape: u64,
}

fn average(places: impl Iterator<Item = Vec2>) -> Vec2 {
    let (x, z, n) = places.fold((0i64, 0i64, 0i64), |(x, z, n), p| (x + i64::from(p.x.0), z + i64::from(p.z.0), n + 1));
    if n == 0 { Vec2::ZERO } else { Vec2::new(Fixed((x / n) as i32), Fixed((z / n) as i32)) }
}

/// Places of a group in rows, one behind the other.
fn places(rules: &Array, columnar: bool, count: usize, spacing: Vec2) -> (Vec<(Vec2, usize, usize)>, Vec<usize>) {
    let shifts = rules.shifts && !columnar;
    let figure = if columnar { Figure::Square } else { rules.figure };
    let gap = if columnar { Fixed::ZERO } else { rules.gap };
    let across = if columnar {
        count.min(COLUMN_WIDTH)
    } else {
        let ratio = f64::from(rules.ratio.0) / 65536.0;
        let mut depth = (count as f64 / ratio).sqrt();
        if rules.max_rows > 0 {
            depth = depth.min(rules.max_rows as f64);
        }
        let mut columns = (count as f64 / depth.ceil() + if rules.shifts { 0.5 } else { 0.0 }).ceil() as usize;
        if columns < rules.min_columns {
            columns = count.min(rules.min_columns);
        }
        if rules.max_columns > 0 && columns > rules.max_columns && depth != rules.max_rows as f64 {
            columns = rules.max_columns;
        }
        columns
    };
    let (mut list, mut used, mut left, mut row) = (Vec::with_capacity(count), Vec::new(), count, 0);
    while left > 0 {
        let mut n = match figure {
            Figure::Triangle => if shifts { row + 1 } else { row * 2 + 1 },
            _ => if shifts { across - row % 2 } else { across },
        };
        if !shifts {
            n = n.min(left);
        }
        let mut side = 1i32;
        for c in 0..n {
            if left == 0 {
                break;
            }
            side = -side;
            let half = c.div_ceil(2) as i32;
            let mut x = if n % 2 == 0 { spacing.x * (side * (c as i32 / 2)) + spacing.x * side / 2 } else { spacing.x * (side * half) };
            if gap > Fixed::ZERO {
                if x == Fixed::ZERO {
                    continue;
                }
                x += gap * side / 2;
            }
            list.push((Vec2::new(x, -(spacing.z * row as i32)), row + 1, (n.div_ceil(2) as i32 + half * side).max(0) as usize));
            left -= 1;
        }
        row += 1;
        used.push(n);
    }
    (list, used)
}

impl World {
    fn group(&self, leader: Id) -> Option<&Formation> {
        self.object(leader)?.formation.as_deref()
    }

    fn group_mut(&mut self, leader: Id) -> Option<&mut Formation> {
        self.object_mut(leader)?.formation.as_deref_mut()
    }

    pub fn members(&self, leader: Id) -> Vec<Id> {
        self.group(leader).map(|g| g.members.iter().map(|m| m.id).collect()).unwrap_or_default()
    }

    /// All other members of the same formation.
    pub(crate) fn companions(&self, id: Id) -> Vec<Id> {
        let leader = self.object(id).and_then(|o| o.leader);
        leader.map(|l| self.members(l)).unwrap_or_default().into_iter().filter(|m| *m != id).collect()
    }

    /// The formation somebody belongs to.
    pub fn formation_of(&self, id: Id) -> Option<&str> {
        self.object(self.object(id)?.leader?).map(|o| o.kind.name.as_str())
    }

    /// Way of moving that belongs to the place in the formation, for example with shields on all sides.
    pub fn posture(&self, id: Id) -> Option<&str> {
        let leader = self.object(self.object(id)?.leader?)?;
        let (group, rules) = (leader.formation.as_deref()?, leader.kind.formation.as_ref()?);
        let member = group.members.iter().find(|m| m.id == id).filter(|_| group.ready && !group.columnar)?;
        let from_end = |n: i32, last: usize| if n < 0 { n + last as i32 + 1 } else { n };
        rules.postures.iter().find(|p| {
            let (row, column, last) = (member.row as i32, member.column as i32, group.columns.get(member.row - 1).copied().unwrap_or(0));
            row >= from_end(p.rows.0, group.rows) && row <= from_end(p.rows.1, group.rows) && column >= from_end(p.columns.0, last) && column <= from_end(p.columns.1, last)
        }).map(|p| p.name.as_str())
    }

    // Joining and leaving

    pub fn can_use_formation(&self, id: Id, name: &str) -> bool {
        self.object(id).is_some_and(|o| o.kind.formations.iter().any(|f| f == name))
    }

    /// Whether enough of these units can take this formation.
    pub fn can_form(&mut self, ids: &[Id], name: &str) -> bool {
        let Some(required) = self.kinds.get(name).ok().and_then(|k| k.formation.as_ref().map(|f| f.required)) else { return false };
        ids.iter().filter(|i| self.can_use_formation(**i, name)).count() >= required
    }

    /// Unite units to a group with a new leader.
    fn form(&mut self, ids: &[Id], name: &str, player: u8) -> Option<Id> {
        let kind = self.kinds.of(name, player, &[]).ok().filter(|k| k.formation.is_some())?;
        let place = average(ids.iter().filter_map(|i| self.place_in_world(*i)));
        let angle = ids.iter().filter_map(|i| self.body(*i)).fold(Fixed::ZERO, |sum, b| sum + b.angle) / ids.len().max(1) as i32;
        let leader = self.objects.len() as Id;
        self.add_as(leader, kind, player, place, angle, None);
        self.enlist(leader, ids);
        Some(leader)
    }

    fn enlist(&mut self, leader: Id, ids: &[Id]) {
        for &id in ids {
            self.object_mut(id).unwrap().leader = Some(leader);
            if let Some(mover) = self.body_mut(id).and_then(|b| b.mover.as_mut()) {
                mover.group = Some(leader);
            }
            let group = self.group_mut(leader).unwrap();
            group.members.push(Member { id, offset: Vec2::ZERO, row: 1, column: 1, finished: true });
            group.ready = false;
        }
        self.set_pace(leader);
    }

    /// The group is as fast as its slowest member and needs as much room as its largest one.
    fn set_pace(&mut self, leader: Id) {
        let factor = self.object(leader).and_then(|o| o.kind.formation.as_ref()).map_or(Fixed::ONE, |f| f.speed);
        let motions: Vec<_> = self.members(leader).into_iter().filter_map(|m| self.object(m)?.kind.motion.clone()).collect();
        let (Some(speed), Some(acceleration)) = (motions.iter().map(|m| m.walk_speed).min(), motions.iter().map(|m| m.acceleration).min()) else { return };
        let Some(largest) = motions.iter().map(|m| crate::ground::Use::Walk(m.passability)).max_by_key(|u| u.clearance()) else { return };
        let Some(body) = self.body_mut(leader) else { return };
        body.outline = Outline::Round(largest.clearance());
        if let Some(mover) = &mut body.mover {
            (mover.walk_speed, mover.acceleration, mover.usage) = (speed * factor, acceleration, largest);
        }
    }

    fn unlink(&mut self, leader: Id, ids: &[Id]) {
        let Some(group) = self.group_mut(leader) else { return };
        group.ready = false;
        for &id in ids {
            if self.object(id).is_none_or(|o| o.leader != Some(leader)) {
                continue;
            }
            self.remember_work(id);
            self.group_mut(leader).unwrap().members.retain(|m| m.id != id);
            let object = self.object_mut(id).unwrap();
            object.leader = None;
            let marching = matches!(object.orders.list.front().map(|o| &o.task), Some(Task::Form { .. }));
            if let Some(mover) = self.body_mut(id).and_then(|b| b.mover.as_mut()) {
                mover.group = None;
            }
            if marching {
                self.finish(id);
            }
        }
    }

    fn dismiss(&mut self, leader: Id, ids: &[Id]) {
        self.unlink(leader, ids);
        let Some(object) = self.object(leader) else { return };
        let (Some(group), Some(rules)) = (object.formation.as_deref(), object.kind.formation.as_ref()) else { return };
        let (rearranges, combat) = (group.rearranges, group.combat);
        if group.members.len() < rules.required {
            self.disband(leader);
            return;
        }
        self.set_pace(leader);
        if rearranges {
            self.form_up(leader, true, true, combat);
        }
    }

    pub fn disband(&mut self, leader: Id) {
        let members = self.members(leader);
        self.unlink(leader, &members);
        self.remove(leader);
    }

    pub fn leave_formation(&mut self, id: Id) {
        if let Some(leader) = self.object(id).and_then(|o| o.leader) {
            self.dismiss(leader, &[id]);
        }
    }

    /// Leave without disturbing the others.
    pub(crate) fn slip_away(&mut self, id: Id) {
        let Some(leader) = self.object(id).and_then(|o| o.leader) else { return };
        let before = std::mem::replace(&mut self.group_mut(leader).unwrap().rearranges, false);
        self.dismiss(leader, &[id]);
        if let Some(group) = self.group_mut(leader) {
            group.rearranges = before;
        }
    }

    /// Who has to get an order that is meant for these units: leaders of formations and those who walk alone.
    /// `forced` changes the formation of a group that already has one.
    pub fn addressees(&mut self, ids: &[Id], player: u8, queued: bool, formation: Option<&str>, forced: bool) -> Vec<Id> {
        if let [single] = ids {
            self.leave_formation(*single);
            return vec![*single];
        }
        let mut wanted: Option<String> = formation.map(str::to_owned);
        let mut leaders: Vec<Id> = Vec::new();
        if wanted.as_deref() != Some(NO_FORMATION) {
            let mut groups: Vec<Id> = ids.iter().filter_map(|i| self.object(*i)?.leader).collect();
            groups.sort_unstable();
            groups.dedup();
            let name = |world: &Self, group: Id| world.object(group).map(|o| o.kind.name.clone());
            if let [group] = groups[..] {
                let size = self.group(group).map_or(0, |g| g.members.len());
                let current = name(self, group);
                if size == ids.len() && ids.iter().all(|i| self.object(*i).is_some_and(|o| o.leader == Some(group))) {
                    self.forget_twins(group);
                    if !forced || wanted == current {
                        leaders.push(group);
                        wanted = current;
                    } else if let Some(new) = &wanted && self.can_form(ids, new) {
                        let place = self.body(group).map(|b| (b.position, b.angle, b.away)).unwrap();
                        self.disband(group);
                        if let Some(leader) = self.form(ids, new, player) {
                            let body = self.body_mut(leader).unwrap();
                            if !place.2 {
                                body.place(place.0);
                                body.angle = place.1;
                            }
                            leaders.push(leader);
                        }
                    }
                } else if !forced {
                    wanted = current;
                }
            } else if let Some(first) = groups.first() && !forced {
                let first = name(self, *first);
                if groups.iter().all(|g| name(self, *g) == first) {
                    wanted = first;
                }
            }
        }
        let (mut formed, mut alone) = (Vec::new(), Vec::new());
        for &id in ids {
            if self.place_in_world(id).is_none() {
                continue;
            }
            let name = wanted.clone().or_else(|| self.formation_of(id).map(str::to_owned)).unwrap_or_else(|| NO_FORMATION.to_owned());
            let none = name == NO_FORMATION;
            if none || !self.can_use_formation(id, wanted.as_deref().unwrap_or(NO_FORMATION)) {
                if none && self.object(id).is_some_and(|o| o.leader.is_some()) {
                    if queued {
                        self.order(id, Order { task: Task::Leave, forced: true }, true, false);
                    } else {
                        self.slip_away(id);
                    }
                }
                alone.push(id);
            } else {
                formed.push(id);
            }
        }
        if !formed.is_empty() && leaders.is_empty() {
            let mut new: Vec<Id> = Vec::new();
            for cluster in self.clusters(&formed) {
                for &id in &cluster {
                    self.leave_formation(id);
                }
                let name = wanted.clone().filter(|n| self.can_form(&cluster, n));
                match name.and_then(|n| self.form(&cluster, &n, player)) {
                    Some(leader) => new.push(leader),
                    None => alone.extend(cluster),
                }
            }
            for leader in &new {
                self.group_mut(*leader).unwrap().twins = new.iter().copied().filter(|l| l != leader).collect();
            }
            leaders = new;
        }
        alone.extend(leaders);
        alone
    }

    /// Units that are close enough to each other belong together.
    fn clusters(&self, ids: &[Id]) -> Vec<Vec<Id>> {
        let limit = i64::from(SEPARATION.0) * i64::from(SEPARATION.0);
        let mut rest: Vec<(Id, Vec2)> = ids.iter().filter_map(|i| Some((*i, self.place_in_world(*i)?))).collect();
        let mut clusters = Vec::new();
        while !rest.is_empty() {
            let mut cluster = vec![rest.remove(0)];
            let mut next = 0;
            while let Some((_, place)) = cluster.get(next).copied() {
                let (close, far): (Vec<_>, Vec<_>) = rest.into_iter().partition(|(_, p)| (*p - place).square() < limit);
                cluster.extend(close);
                rest = far;
                next += 1;
            }
            clusters.push(cluster.into_iter().map(|(id, _)| id).collect());
        }
        clusters
    }

    fn forget_twins(&mut self, leader: Id) {
        let twins = self.group_mut(leader).map(|g| std::mem::take(&mut g.twins)).unwrap_or_default();
        for twin in twins {
            if let Some(group) = self.group_mut(twin) {
                group.twins.retain(|t| *t != leader);
            }
        }
    }

    // Taking up places

    /// Where the orders lead one after the other.
    fn stops(&self, leader: Id) -> Vec<Vec2> {
        let mut stops = Vec::new();
        for order in self.object(leader).iter().flat_map(|o| &o.orders.list) {
            match &order.task {
                Task::Walk(place) | Task::GatherNear { place, .. } | Task::TreasureNear(place) => stops.push(*place),
                Task::WalkAndFight(route) | Task::Patrol(route) => stops.push(route.place),
                task => {
                    stops.extend(task.target().and_then(|t| self.place_in_world(t)));
                    break;
                }
            }
        }
        stops
    }

    fn way_to_go(&self, leader: Id) -> Fixed {
        let Some(mut place) = self.body(leader).filter(|b| !b.away).map(|b| b.position) else { return Fixed::ZERO };
        let mut sum = 0i64;
        for stop in self.stops(leader) {
            sum += i64::from((stop - place).length().0);
            place = stop;
        }
        Fixed(sum.min(i64::from(i32::MAX)) as i32)
    }

    /// Send everybody to their place. `center`: the leader goes to the middle first. `forced`: at once and not after other orders.
    pub(crate) fn form_up(&mut self, leader: Id, center: bool, forced: bool, combat: bool) {
        let active: Vec<(Id, Vec2)> = self.members(leader).into_iter().filter_map(|m| Some((m, self.place_in_world(m)?))).collect();
        let (Some(body), Some(rules)) = (self.body(leader), self.object(leader).and_then(|o| o.kind.formation.clone())) else { return };
        if active.is_empty() {
            return;
        }
        let (away, old) = (body.away, body.angle);
        if center || away {
            let middle = average(active.iter().map(|a| a.1));
            let angle = self.stops(leader).first().filter(|s| (**s - middle).length() > Fixed::ONE).map_or(old, |s| (*s - middle).angle());
            let turn = Fixed(((angle - old).0).rem_euclid((PI * 2).0));
            let small = turn < rules.max_turn || turn > PI * 2 - rules.max_turn;
            let body = self.body_mut(leader).unwrap();
            body.place(middle);
            (body.angle, body.previous_angle, body.away) = (angle, angle, false);
            if away || !small {
                self.group_mut(leader).unwrap().ready = false;
            }
        }
        let columnar = self.way_to_go(leader) > COLUMN_FROM;
        let group = self.group_mut(leader).unwrap();
        if columnar != group.columnar {
            (group.columnar, group.ready) = (columnar, false);
        }
        group.combat = combat;
        if !group.ready {
            self.arrange(leader, &rules, &active);
        }
        let body = self.body(leader).unwrap();
        let (place, angle) = (body.position, body.angle);
        let group = self.group_mut(leader).unwrap();
        if forced {
            group.members.iter_mut().for_each(|m| m.finished = false);
        }
        let members = group.members.clone();
        let far = |a: Fixed, b: Fixed| a.max(b);
        let least = members.iter().fold(Vec2::ZERO, |all, m| Vec2::new(-far(-all.x, -m.offset.x), -far(-all.z, -m.offset.z)));
        let most = members.iter().fold(Vec2::ZERO, |all, m| Vec2::new(far(all.x, m.offset.x), far(all.z, m.offset.z)));
        group.size = most - least;
        for (id, here) in active {
            let Some(member) = members.iter().find(|m| m.id == id) else { continue };
            if !forced && (place + member.offset.rotated(angle) - here).length() <= Fixed::ONE {
                continue;
            }
            self.order(id, Order { task: Task::Form { leader, offset: member.offset }, forced: false }, !forced, false);
        }
    }

    /// Decide who stands where, so that the ways to the places are short.
    fn arrange(&mut self, leader: Id, rules: &Array, active: &[(Id, Vec2)]) {
        let count = active.len();
        let columnar = self.group(leader).unwrap().columnar;
        let sizes = active.iter().filter_map(|(id, _)| self.footprint(*id)).map(|s| match s {
            Shape::Circle(radius) => Vec2::new(radius * 2, radius * 2),
            Shape::Square(width, depth) => Vec2::new(width, depth),
        });
        let size = average(sizes);
        let spacing = if size == Vec2::ZERO { Vec2::new(Fixed::ONE, Fixed::ONE) } else { Vec2::new(size.x * rules.separation.x, size.z * rules.separation.z) };
        let (mut spots, columns) = if rules.figure == Figure::Scattered && !columnar {
            let width = Fixed(((count as f64).sqrt() * f64::from((spacing.x + spacing.z).0) * 2.5) as i32);
            ((0..count).map(|i| (Vec2::new(self.random.between(Fixed::ZERO, width), self.random.between(Fixed::ZERO, width)), 1, i + 1)).collect(), vec![count])
        } else {
            places(rules, columnar, count, spacing)
        };
        if rules.sloppiness > Fixed::ZERO {
            for spot in &mut spots {
                spot.0 = spot.0 + Vec2::new(self.random.between(-rules.sloppiness, rules.sloppiness), self.random.between(-rules.sloppiness, rules.sloppiness));
            }
        }
        let middle = average(spots.iter().map(|s| s.0));
        spots.iter_mut().for_each(|s| s.0 = s.0 - middle);
        match rules.filling {
            _ if columnar => {}
            Filling::Rows => {}
            Filling::FromTheSides => spots.sort_by_key(|s| std::cmp::Reverse(s.0.x.0.abs())),
            Filling::ToTheCenter => spots.sort_by_key(|s| std::cmp::Reverse(s.0.x.0.abs().max(s.0.z.0.abs()))),
        }
        // The first classes get the first places; those who fit nowhere come last.
        let sorting: Vec<Word> = if columnar { rules.column_sorting.clone() } else { rules.sorting.clone() };
        let rank = |id: Id| self.object(id).and_then(|o| sorting.iter().position(|c| o.kind.is(*c))).unwrap_or(sorting.len());
        let body = self.body(leader).unwrap();
        let (place, angle) = (body.position, body.angle);
        let mut placed: Vec<(Id, Vec2, usize, usize)> = Vec::with_capacity(count);
        for class in (0..=sorting.len()).rev() {
            let people: Vec<&(Id, Vec2)> = active.iter().filter(|(id, _)| rank(*id) == class).collect();
            let mut free = spots.split_off(spots.len() - people.len());
            for (id, here) in people {
                let nearest = (0..free.len()).min_by_key(|i| ((place + free[*i].0.rotated(angle) - *here).square(), *i)).unwrap();
                let (offset, row, column) = free.remove(nearest);
                placed.push((*id, offset, row, column));
            }
        }
        let group = self.group_mut(leader).unwrap();
        for (id, offset, row, column) in placed {
            if let Some(member) = group.members.iter_mut().find(|m| m.id == id) {
                (member.offset, member.row, member.column) = (offset, row, column);
            }
        }
        (group.rows, group.columns, group.ready) = (columns.len(), columns, true);
    }

    /// Unite with groups that belong together and change between column and formation on the way.
    fn keep_shape(&mut self, leader: Id) {
        let time = self.time;
        let Some(group) = self.group_mut(leader) else { return };
        if !group.rearranges || time < group.next_shape {
            return;
        }
        group.next_shape = time + SECOND;
        let half = |g: &Formation| g.size.x.max(g.size.z) / 2;
        let (twins, own) = (group.twins.clone(), half(group));
        for twin in twins.into_iter().filter(|t| *t > leader) {
            let (Some(here), Some(there), Some(other)) = (self.body(leader).filter(|b| !b.away), self.body(twin).filter(|b| !b.away), self.group(twin)) else { continue };
            if (here.position - there.position).length() > own + half(other) + SEPARATION {
                continue;
            }
            let members = self.members(twin);
            self.forget_twins(twin);
            self.disband(twin);
            self.enlist(leader, &members);
            let combat = self.group(leader).unwrap().combat;
            self.form_up(leader, true, true, combat);
        }
        let columnar = self.way_to_go(leader) > COLUMN_FROM;
        let group = self.group(leader).unwrap();
        if columnar != group.columnar {
            let combat = group.combat;
            self.form_up(leader, false, true, combat);
        }
    }

    // Following orders

    pub(crate) fn has_finished(&mut self, id: Id) {
        let Some(leader) = self.object(id).and_then(|o| o.leader) else { return };
        let angle = self.body(leader).filter(|b| !b.away).map(|b| b.angle);
        if let Some(member) = self.group_mut(leader).and_then(|g| g.members.iter_mut().find(|m| m.id == id)) {
            member.finished = true;
        }
        if let (Some(angle), Some(body)) = (angle, self.body_mut(id)) {
            body.angle = angle;
        }
    }

    /// Walk to the own place and keep it while the leader moves.
    pub(crate) fn keep_place(&mut self, id: Id, leader: Id, offset: Vec2, stage: Stage, news: Option<News>) -> Next {
        if self.object(id).unwrap().leader != Some(leader) || !self.can_move(id) || stage != Stage::New && matches!(news, Some(News::Arrived | News::Failed)) {
            self.finish(id);
            return Next::Again;
        }
        if stage == Stage::New {
            if self.object(id).unwrap().kind.arms.pack.as_ref().is_some_and(|p| !p.is_packed) {
                if self.object(leader).is_none_or(|o| o.orders.list.is_empty()) {
                    self.finish(id);
                } else {
                    self.order(id, Order { task: Task::Pack, forced: true }, false, true);
                }
                return Next::Again;
            }
            let body = self.body_mut(id).unwrap();
            body.go(Request { aim: Aim::Offset(leader, offset), min: Fixed::ZERO, max: Some(Fixed::ZERO) });
            body.mover.as_mut().unwrap().in_formation = true;
            self.stage(id, Stage::Going);
        }
        Next::Wait
    }

    pub(crate) fn lead(&mut self, id: Id) {
        self.keep_shape(id);
        for _ in 0..8 {
            let Some(object) = self.object(id) else { return };
            let Some(order) = object.orders.list.front().cloned() else {
                self.rest(id);
                return;
            };
            let stage = object.orders.stage;
            let news = self.body_mut(id).and_then(|b| b.mover.as_mut()).and_then(|m| m.news.take());
            if self.direct(id, &order, stage, news) == Next::Wait {
                return;
            }
        }
    }

    /// Without orders, everybody goes back to their place once nobody has anything to do any more.
    fn rest(&mut self, id: Id) {
        let time = self.time;
        let group = self.group_mut(id).unwrap();
        group.rearranges = false;
        if time < group.next_rest {
            return;
        }
        group.next_rest = time + REST_INTERVAL;
        if self.members(id).into_iter().all(|m| self.object(m).is_some_and(|o| o.orders.list.is_empty())) {
            self.form_up(id, false, false, false);
        }
    }

    /// The way of the whole group to its goal.
    fn set_out(&mut self, id: Id, request: Request, stage: Stage, combat: bool) -> Next {
        if !self.can_move(id) {
            self.finish(id);
            return Next::Again;
        }
        self.group_mut(id).unwrap().rearranges = true;
        self.form_up(id, true, true, combat);
        self.body_mut(id).unwrap().go(request);
        self.stage(id, stage);
        Next::Wait
    }

    /// Everybody does the work for themselves, while the leader waits outside of the world.
    fn delegate(&mut self, id: Id, action: impl Fn(&mut Self, Id)) -> Next {
        self.group_mut(id).unwrap().members.iter_mut().for_each(|m| m.finished = false);
        for member in self.members(id) {
            action(self, member);
        }
        self.disperse(id)
    }

    fn disperse(&mut self, id: Id) -> Next {
        let time = self.time;
        let Some(group) = self.group_mut(id) else { return Next::Wait };
        group.rearranges = false;
        let body = self.body_mut(id).unwrap();
        body.stop();
        body.away = true;
        self.stage(id, Stage::Dispersed(time + SECOND));
        for member in self.members(id) {
            if matches!(self.object(member).and_then(|o| o.orders.list.front()).map(|o| &o.task), Some(Task::Form { .. })) {
                self.finish(member);
            }
        }
        Next::Wait
    }

    fn all_finished(&self, id: Id) -> bool {
        self.group(id).is_none_or(|g| g.members.iter().all(|m| m.finished || self.object(m.id).is_none_or(|o| o.orders.list.is_empty())))
    }

    /// Whether somebody of the group has found an enemy on the way.
    fn engage_all(&mut self, id: Id, route: &Route) -> bool {
        let mut found = false;
        for member in self.members(id) {
            if let Some(target) = self.find_enemy(member, Some(route)) {
                let order = self.attack_order(target, route.capture, false);
                if !found {
                    self.group_mut(id).unwrap().members.iter_mut().for_each(|m| m.finished = false);
                }
                self.order(member, order, false, false);
                found = true;
            } else if self.is_healer(member) && let Some(patient) = self.find_patient(member) {
                self.order(member, Order { task: Task::Heal(patient), forced: false }, false, true);
                found = true;
            }
        }
        found
    }

    /// Distance from which at least one member can attack.
    fn assault_range(&self, id: Id, target: Id) -> (Fixed, Fixed) {
        let mut range = (Fixed::ZERO, Fixed::ZERO);
        for member in self.members(id) {
            // Nobody thinks of capturing here, or archers would march right up to a building.
            if let Some((min, max)) = self.best_form(member, target, false).and_then(|f| self.attack_distance(member, target, f)) {
                range = (-(-range.0).max(-min), range.1.max(max));
            }
        }
        (range.0, range.1 + self.group(id).map_or(Fixed::ZERO, |g| g.size.z / 2))
    }

    /// Attack with everybody; a formation is attacked where it is closest.
    fn assault(&mut self, id: Id, target: Id, capture: bool, hunting: bool) -> Next {
        let enemies = self.object(target).and_then(|o| o.leader).map(|l| self.members(l)).unwrap_or_else(|| vec![target]);
        self.delegate(id, |world, member| {
            let Some(here) = world.place_in_world(member) else { return };
            let closest = enemies.iter().copied().filter(|e| world.can_attack(member, *e, None)).filter_map(|e| Some(((world.place_in_world(e)? - here).square(), e))).min();
            let last = world.body(target).map_or(here, |b| b.position);
            let target = closest.map_or(target, |c| c.1);
            world.give(member, Task::Attack { target, capture, form: None, hunting, last }, true, false, false);
        })
    }

    fn direct(&mut self, id: Id, order: &Order, stage: Stage, news: Option<News>) -> Next {
        let time = self.time;
        let there = matches!(news, Some(News::Arrived | News::Failed));
        match stage {
            Stage::Dispersed(check) => {
                if time < check {
                    return Next::Wait;
                }
                if !self.all_finished(id) {
                    self.stage(id, Stage::Dispersed(check + SECOND));
                    return Next::Wait;
                }
                if matches!(order.task, Task::WalkAndFight(_) | Task::Patrol(_)) {
                    self.stage(id, Stage::New);
                    return Next::Again;
                }
                self.finish(id);
                self.form_up(id, true, false, false);
                // Defensive people now defend the place where they are, not the one they came from.
                if let Some(place) = self.place_in_world(id) {
                    self.members(id).into_iter().for_each(|m| self.hold(m, place));
                }
                return Next::Again;
            }
            Stage::Scattered(until) => {
                if time < until {
                    return Next::Wait;
                }
                self.stage(id, Stage::New);
                return Next::Again;
            }
            _ => {}
        }
        // Everything below happens on the way or before.
        let hunts = matches!(order.task, Task::Gather { target, .. } if self.must_kill(target));
        if let Some(target) = order.task.target() && !hunts && (self.place_in_world(target).is_none() || stage == Stage::New && self.is_hidden(self.object(id).unwrap().owner, target)) {
            self.finish(id);
            return Next::Again;
        }
        let close = |world: &Self, target: Id, range: i32| world.within(id, target, Fixed::int(range));
        let to = |aim: Aim, max: Fixed| Request { aim, min: Fixed::ZERO, max: Some(max) };
        match &order.task {
            Task::Walk(_) | Task::WalkTo(..) => {
                let (aim, range) = match order.task {
                    Task::Walk(place) => (Aim::Place(place), Fixed::ZERO),
                    Task::WalkTo(target, range) => (Aim::Object(target), range),
                    _ => return Next::Wait,
                };
                if stage == Stage::New {
                    if let Aim::Place(place) = aim {
                        self.members(id).into_iter().for_each(|m| self.hold(m, place));
                    }
                    return self.set_out(id, to(aim, range), Stage::Going, false);
                }
                if there {
                    self.finish(id);
                    return Next::Again;
                }
                if news == Some(News::VeryObstructed) {
                    // Get past the obstacle one by one.
                    for member in self.members(id).into_iter().filter(|m| self.can_move(*m)).collect::<Vec<_>>() {
                        self.body_mut(member).unwrap().go(to(aim, range));
                    }
                    self.stage(id, Stage::Scattered(time + SCATTER_TIME));
                }
                Next::Wait
            }
            Task::WalkAndFight(route) | Task::Patrol(route) => {
                let patrols = matches!(order.task, Task::Patrol(_));
                match stage {
                    Stage::Waiting(until) => {
                        if self.engage_all(id, route) {
                            return self.disperse(id);
                        }
                        if time >= until {
                            self.finish(id);
                            return Next::Again;
                        }
                        Next::Wait
                    }
                    Stage::Tracking { check, .. } => {
                        if time >= check {
                            if self.engage_all(id, route) {
                                return self.disperse(id);
                            }
                            self.stage(id, Stage::Tracking { check: time + SECOND, chasing: false });
                        }
                        let place = self.body(id).unwrap().position;
                        let near = patrols && news.is_some() && (place - route.place).length() <= Fixed::int(12);
                        if !(there || near) {
                            return Next::Wait;
                        }
                        if !patrols {
                            self.finish(id);
                            return Next::Again;
                        }
                        let wait = self.object(id).unwrap().kind.arms.behaviour.as_ref().map_or(0, |b| u64::from(b.patrol_wait) * 1000);
                        let orders = &mut self.object_mut(id).unwrap().orders;
                        if orders.list.len() == 1 {
                            let start = orders.patrol_start.unwrap_or(place);
                            orders.list.push_back(Order { task: Task::Patrol(Route { place: start, ..route.clone() }), forced: true });
                        }
                        orders.list.push_back(order.clone());
                        self.body_mut(id).unwrap().stop();
                        self.stage(id, Stage::Waiting(time + wait));
                        Next::Wait
                    }
                    _ => {
                        self.members(id).into_iter().for_each(|m| self.hold(m, route.place));
                        if patrols {
                            let place = self.body(id).unwrap().position;
                            self.object_mut(id).unwrap().orders.patrol_start.get_or_insert(place);
                        }
                        self.set_out(id, to(Aim::Place(route.place), Fixed::ZERO), Stage::Tracking { check: time, chasing: false }, true)
                    }
                }
            }
            &Task::Attack { target, capture, hunting, .. } => {
                let (min, max) = self.assault_range(id, target);
                let apart = self.apart(id, target).unwrap_or(Fixed::ZERO);
                if there || stage == Stage::New && apart >= min && apart <= max {
                    return self.assault(id, target, capture, hunting);
                }
                if stage == Stage::New {
                    return self.set_out(id, Request { aim: Aim::Object(target), min, max: Some(max) }, Stage::Going, true);
                }
                Next::Wait
            }
            &Task::Garrison(target) | &Task::Occupy(target) => {
                let range = self.object(target).and_then(|o| o.kind.garrison.as_ref()).map_or(Fixed::int(2), |g| g.loading_range);
                if there || self.within(id, target, range) {
                    let task = order.task.clone();
                    return self.delegate(id, |world, member| world.give(member, task.clone(), true, false, false));
                }
                if stage == Stage::New {
                    return self.set_out(id, to(Aim::Object(target), range), Stage::Going, false);
                }
                Next::Wait
            }
            Task::Guard(target) => {
                for member in self.members(id) {
                    self.give(member, Task::Guard(*target), true, false, false);
                }
                self.disband(id);
                Next::Wait
            }
            Task::Gather { .. } if hunts => {
                self.hunt(id, order);
                Next::Again
            }
            Task::Gather { target, .. } | Task::Heal(target) | Task::Repair { target, .. } | Task::Return(target) | Task::Treasure(target) => {
                let range = if matches!(order.task, Task::Treasure(_)) { 20 } else { 10 };
                if close(self, *target, range) {
                    let task = order.task.clone();
                    return self.delegate(id, |world, member| world.give(member, task.clone(), true, false, false));
                }
                if stage == Stage::New {
                    return self.set_out(id, to(Aim::Object(*target), Fixed::int(range)), Stage::Going, false);
                }
                if there {
                    self.finish(id);
                    return Next::Again;
                }
                Next::Wait
            }
            Task::GatherNear { place, .. } | Task::TreasureNear(place) => {
                if there || (self.body(id).unwrap().position - *place).length() <= Fixed::int(20) {
                    let task = order.task.clone();
                    return self.delegate(id, |world, member| world.give(member, task.clone(), true, false, false));
                }
                if stage == Stage::New {
                    return self.set_out(id, to(Aim::Place(*place), Fixed::int(20)), Stage::Going, false);
                }
                Next::Wait
            }
            Task::Pack | Task::Unpack | Task::Drop => {
                let task = order.task.clone();
                self.delegate(id, |world, member| world.order(member, Order { task: task.clone(), forced: true }, false, false))
            }
            _ => {
                self.finish(id);
                Next::Again
            }
        }
    }
}
