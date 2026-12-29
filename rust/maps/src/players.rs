//! Who plays and where everybody starts.
use crate::constraint::{ANYWHERE, Constraint};
use crate::map::RandomMap;
use crate::placer::{Everywhere, Placer};
use crate::vector::{Number, Vec2, around, points_on_arc, points_on_circle, shortest_round_trip, times, vec2};
use std::f64::consts::PI;

/// Which player starts where. Players have the numbers from one on.
#[derive(Clone, Default)]
pub struct Placement {
    pub ids: Vec<usize>,
    pub positions: Vec<Vec2>,
    /// Angles on the circle that players stand on, if they do.
    pub angles: Vec<f64>,
    pub start_angle: f64,
    /// Where the teams are together, if they are.
    pub strongholds: Vec<Stronghold>,
}

impl Placement {
    pub fn new(ids: Vec<usize>, positions: Vec<Vec2>) -> Self {
        Self {
            ids,
            positions,
            ..Self::default()
        }
    }
}

/// A place where the members of a team are together.
#[derive(Clone)]
pub struct Stronghold {
    pub position: Vec2,
    pub angle: f64,
    pub radius: f64,
}

/// Every order of the things, beginning with the given one (B. R. Heap).
fn for_each_order(things: &mut [Vec2], mut visit: impl FnMut(&[Vec2])) {
    let mut counts = vec![0; things.len()];
    visit(things);
    let mut i = 0;
    while i < things.len() {
        if counts[i] < i {
            things.swap(if i % 2 == 0 { 0 } else { counts[i] }, i);
            visit(things);
            counts[i] += 1;
            i = 0;
        } else {
            counts[i] = 0;
            i += 1;
        }
    }
}

impl RandomMap<'_> {
    pub fn player_count(&self) -> usize {
        self.settings.players.len()
    }

    /// Civilization of a player.
    pub fn civ(&self, player: usize) -> &str {
        &self.settings.players[player - 1].civ
    }

    /// Team of a player, -1 without one.
    pub fn team(&self, player: usize) -> i32 {
        self.settings.players[player - 1].team
    }

    pub fn are_allies(&self, player1: usize, player2: usize) -> bool {
        self.team(player1) != -1 && self.team(player1) == self.team(player2)
    }

    pub fn players(&self) -> Vec<usize> {
        (1..=self.player_count()).collect()
    }

    /// Players ordered by team; those of the same team are in any order.
    pub fn players_by_team(&self) -> Vec<usize> {
        self.by_team(&self.players())
    }

    fn by_team(&self, players: &[usize]) -> Vec<usize> {
        let mut players = self.random.shuffled(players);
        players.sort_by_key(|p| self.team(*p));
        players
    }

    /// Players in an order that puts those of different teams next to each other.
    pub fn players_alternating(&self) -> Vec<usize> {
        let players = self.players_by_team();
        let half = players.len() / 2;
        let mut result: Vec<usize> = (0..half).flat_map(|i| [players[i], players[players.len() - 1 - i]]).collect();
        if players.len() % 2 == 1 {
            result.push(players[half]);
        }
        result
    }

    /// Players of every team. Players without one are on their own.
    pub fn teams(&self) -> Vec<Vec<usize>> {
        let mut numbers: Vec<i32> = self.settings.players.iter().map(|p| p.team).filter(|t| *t != -1).collect();
        numbers.sort_unstable();
        numbers.dedup();
        let of_team = |team: &i32| self.players().into_iter().filter(|p| self.team(*p) == *team).collect();
        let alone = self.players().into_iter().filter(|p| self.team(*p) == -1).map(|p| vec![p]);
        numbers.iter().map(of_team).chain(alone).collect()
    }

    /// Two sides with about the same number of players. Teams stay together unless there is only one.
    fn two_sides(&self, players: &[usize]) -> [Vec<usize>; 2] {
        let mut teams: Vec<(i32, Vec<usize>)> = Vec::new();
        for player in players {
            let team = self.team(*player);
            match teams.iter_mut().find(|(t, _)| *t == team) {
                Some((_, members)) => members.push(*player),
                None => teams.push((team, vec![*player])),
            }
        }
        let alone = teams
            .iter()
            .find(|(t, _)| *t == -1)
            .map(|(_, members)| members.clone())
            .unwrap_or_default();
        let mut teams: Vec<Vec<usize>> = teams.into_iter().filter(|(t, _)| *t != -1).map(|(_, members)| members).collect();
        teams.extend(alone.into_iter().map(|p| vec![p]));
        if let [only] = &teams[..] {
            let (first, second) = only.split_at(only.len() / 2);
            teams = vec![second.to_vec(), first.to_vec()];
        }
        teams.sort_by_key(|team| std::cmp::Reverse(team.len()));
        let mut sides = [Vec::new(), Vec::new()];
        for team in teams {
            let side = usize::from(sides[0].len() > sides[1].len());
            sides[side].extend(team);
        }
        sides
    }

    /// Players where the settings of the match want them.
    pub fn place_by_pattern(&self, distance: impl Number, distance_in_team: impl Number, angle: f64) -> Placement {
        self.place_as(self.settings.player_placement, distance, distance_in_team, angle)
    }

    pub fn place_as(&self, pattern: &str, distance: impl Number, distance_in_team: impl Number, angle: f64) -> Placement {
        let (distance, distance_in_team) = (distance.number(), distance_in_team.number());
        match pattern {
            "river" => self.place_beside_river(angle, distance),
            "groupedLines" => self.place_in_lines(&self.teams(), distance, distance_in_team, angle),
            "stronghold" => self.place_in_strongholds(&self.teams(), distance, distance_in_team * 1.4, angle),
            "randomGroup" => self
                .find_random_places(&self.players(), &ANYWHERE)
                .unwrap_or_else(|| self.place_in_circle(distance, angle, self.center())),
            _ => self.place_in_circle(distance, angle, self.center()),
        }
    }

    /// Players on a circle around the center of the map, starting anywhere.
    pub fn place_in_any_circle(&self, radius: impl Number) -> Placement {
        self.place_in_circle(radius, self.random.angle(), self.center())
    }

    pub fn place_in_circle(&self, radius: impl Number, start_angle: f64, center: Vec2) -> Placement {
        let (positions, angles) = points_on_circle(self.player_count(), start_angle, radius, center);
        Placement {
            ids: self.players(),
            positions: positions.into_iter().map(Vec2::round).collect(),
            angles,
            start_angle,
            ..Placement::default()
        }
    }

    /// Places on a circle with an own angle for every player.
    pub fn places_with_angles(&self, radius: impl Number, center: Vec2, angle: impl Fn(f64) -> f64) -> (Vec<Vec2>, Vec<f64>) {
        times(self.player_count())
            .map(|i| angle(i as f64))
            .map(|a| (around(center, radius, a).round(), a))
            .unzip()
    }

    /// A place for each of the players on two opposite arcs; teams stay on the same one.
    pub fn places_on_arcs(
        &self,
        players: &[usize],
        center: Vec2,
        radius: impl Number,
        map_angle: f64,
        start_angle: f64,
        end_angle: f64,
    ) -> Vec<Vec2> {
        let sides = self.two_sides(players);
        let arc = |count: usize, start: f64, end: f64| {
            let (places, _) = points_on_arc(count + 2, end - start, start, radius, center);
            places[1..=count].iter().map(|p| p.round()).collect::<Vec<_>>()
        };
        let places = [
            arc(sides[0].len(), map_angle + start_angle, map_angle + end_angle),
            arc(sides[1].len(), map_angle - start_angle, map_angle - end_angle),
        ];
        let place = |player: &usize| {
            let found = |side: usize| sides[side].iter().position(|p| p == player).map(|i| places[side][i]);
            found(0).or_else(|| found(1)).expect("everybody is on one side")
        };
        players.iter().map(place).collect()
    }

    /// Players on two parallel lines. With two teams of the same size each has its own line.
    pub fn place_beside_river(&self, angle: f64, width: impl Number) -> Placement {
        let (count, width) = (self.player_count(), width.number());
        let even = count % 2 == 0;
        let position = |i: usize| {
            let first_side = i.is_multiple_of(2);
            let offset = if even || first_side { (i as f64 + 1.0) % 2.0 } else { 0.0 };
            let more = match (even, first_side) {
                (true, _) => 0.0,
                (false, true) => 1.0,
                (false, false) => -1.0,
            };
            let share = ((i as f64 - 1.0 + offset) / 2.0 + 1.0) / ((count as f64 + more) / 2.0 + 1.0);
            let place = vec2(width * (i % 2) as f64 + (self.size() - width) / 2.0, self.tiles(share));
            place.rotate_around(angle, self.center()).round()
        };
        self.group_teams(&self.players(), (0..count).map(position).collect())
    }

    /// Places on two parallel lines that are shifted against each other.
    pub fn places_on_lines(&self, angle: f64, center: Vec2, width: impl Number) -> Vec<Vec2> {
        let count = self.player_count() as f64;
        let place = |i: usize| {
            vec2(
                self.tiles((i as f64 + 1.0) / (count + 1.0) - 0.5),
                width.number() * ((i % 2) as f64 - 1.0 / 2.0),
            )
        };
        times(count).map(|i| (center + place(i).rotate(angle)).round()).collect()
    }

    /// Every team in a line that points away from the center.
    pub fn place_in_lines(
        &self,
        teams: &[Vec<usize>],
        distance: impl Number,
        distance_in_team: impl Number,
        start_angle: f64,
    ) -> Placement {
        let across = 2.0 * self.player_count() as f64 / teams.len() as f64;
        let farthest = self.tiles(if across == 2.0 { 0.45 } else { 0.66 + (-0.01 * across) });
        let step = distance_in_team.number() * (3.00 + (-0.225 * across));
        let mut placement = Placement::default();
        for (i, team) in teams.iter().enumerate() {
            let mut nearest = distance.number();
            if nearest + team.len() as f64 * step > farthest {
                nearest = farthest - team.len() as f64 * step;
            }
            let angle = start_angle + (i as f64 + 1.0) * 2.0 * PI / teams.len() as f64;
            for (p, player) in team.iter().enumerate() {
                placement.ids.push(*player);
                placement
                    .positions
                    .push(around(self.center(), nearest + p as f64 * step, angle).round());
            }
        }
        placement
    }

    /// Every team in a circle of its own.
    pub fn place_in_strongholds(
        &self,
        teams: &[Vec<usize>],
        distance: impl Number,
        distance_in_team: impl Number,
        start_angle: f64,
    ) -> Placement {
        let (distance, distance_in_team) = (distance.number(), distance_in_team.number());
        let radius = |team: &Vec<usize>| {
            if team.len() == 1 {
                0.0
            } else {
                distance_in_team / 2.0 / libm::sin(PI / team.len() as f64)
            }
        };
        let radii: Vec<f64> = teams.iter().map(radius).collect();
        let gap = (distance * 2.0 * PI - 2.0 * radii.iter().copied().reduce(|a, b| a + b).unwrap_or(0.0)) / radii.len() as f64;
        let mut placement = Placement::default();
        let mut team_angle = start_angle;
        for (i, team) in teams.iter().enumerate() {
            team_angle += (gap + radii[(i + radii.len() - 1) % radii.len()] + radii[i]) / distance;
            let position = around(self.center(), distance * 0.8, team_angle);
            for (p, player) in team.iter().enumerate() {
                let angle = start_angle + (p as f64 + 1.0) * 2.0 * PI / team.len() as f64;
                placement.ids.push(*player);
                placement.positions.push(around(position, radii[i], angle).round());
            }
            placement.strongholds.push(Stronghold {
                position,
                angle: team_angle,
                radius: radii[i],
            });
        }
        placement
    }

    /// Players anywhere on allowed ground, far enough from each other and with teams close together.
    pub fn place_at_random(&self, players: &[usize], constraint: impl Into<Constraint>) -> Placement {
        self.find_random_places(players, constraint).unwrap_or_else(|| {
            self.fail("there is no room for all players".into());
            Placement::new(self.players(), vec![self.center(); self.player_count()])
        })
    }

    /// The same, but nothing if there is no room.
    pub fn find_random_places(&self, players: &[usize], constraint: impl Into<Constraint>) -> Option<Placement> {
        let border = self.tiles(0.08);
        let center = self.center();
        let mut apart = self.tiles(0.25) * self.tiles(0.25);
        let allowed = Everywhere.place(self, &constraint.into())?;
        if allowed.is_empty() {
            return None;
        }
        let mut places: Vec<Vec2> = Vec::new();
        let (mut failed, mut restarts) = (0, 0);
        while places.len() < self.player_count() {
            let place = *self.random.pick(&allowed);
            let outside = place.distance_to_squared(center) > (center.x - border) * (center.x - border);
            if !outside && places.iter().all(|p| p.distance_to_squared(place) >= apart) {
                places.push(place);
                continue;
            }
            failed += 1;
            if failed > 500 {
                places.clear();
                failed = 0;
                restarts += 1;
                if restarts % 25 == 0 {
                    apart *= 0.95;
                }
                if restarts == 500 {
                    return None;
                }
            }
        }
        Some(self.group_teams(players, places))
    }

    /// Gives everybody one of the places, so that members of teams are close to each other.
    fn group_teams(&self, players: &[usize], places: Vec<Vec2>) -> Placement {
        let ids = self.by_team(players);
        let mut places = self.random.shuffled(&places);
        places.truncate(ids.len());
        let same_team: Vec<bool> = ids.windows(2).map(|p| self.are_allies(p[0], p[1])).collect();
        let mut best = (f64::INFINITY, Vec::new());
        for_each_order(&mut places, |places| {
            let (mut sum, mut team_sum, mut team_size) = (0.0, 0.0, 0.0);
            for (i, same) in same_team.iter().enumerate() {
                team_size += 1.0;
                if *same {
                    team_sum += places[i].distance_to(places[i + 1]);
                } else {
                    sum += team_sum / team_size;
                    (team_sum, team_size) = (0.0, 0.0);
                }
            }
            if team_size > 0.0 {
                sum += team_sum / team_size;
            }
            if sum < best.0 {
                best = (sum, places.to_vec());
            }
        });
        Placement::new(ids, best.1)
    }

    /// Gives everybody one of the places, so that members of teams follow each other on a round trip.
    pub fn place_on_round_trip(&self, places: &[Vec2]) -> Placement {
        let places: Vec<Vec2> = shortest_round_trip(places).into_iter().map(|i| places[i]).collect();
        let ids = self.players_by_team();
        let count = ids.len();
        let widest_team = |shift: usize| {
            let team = |i: usize| self.team(ids[(i + shift) % count]);
            let pairs = (0..count)
                .flat_map(|i| (i + 1..count).map(move |j| (i, j)))
                .filter(|(i, j)| team(*i) == team(*j));
            pairs.map(|(i, j)| places[i].distance_to(places[j])).fold(0.0, f64::max)
        };
        let mut best = (f64::INFINITY, 0);
        for shift in 0..count {
            let widest = widest_team(shift);
            if widest < best.0 {
                best = (widest, shift);
            }
        }
        Placement::new((0..count).map(|i| ids[(i + best.1) % count]).collect(), places)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn visits_every_order_once() {
        let mut seen = Vec::new();
        for_each_order(&mut [vec2(0, 0), vec2(1, 0), vec2(2, 0), vec2(3, 0)], |order| {
            let order: Vec<i32> = order.iter().map(|p| p.x as i32).collect();
            assert!(!seen.contains(&order));
            seen.push(order);
        });
        assert_eq!(seen.len(), 24);
        assert_eq!(seen[0], [0, 1, 2, 3]);
    }
}
