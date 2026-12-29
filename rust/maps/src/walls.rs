//! Walls made of pieces that are named by what they are: `long`, `medium`, `short`, `tower`, `gate`, `cornerIn`, `cornerOut`, `start`, `end`,
//! `fort`, `entry`, `entryTower`, `gap_3.6` for tiles without anything, `turn_0.25` for a bend by a part of a half turn, and any building of
//! the people like `barracks`.
use crate::constraint::{ANYWHERE, Constraint};
use crate::map::{Object, RandomMap};
use crate::terrain::{Name, name};
use crate::vector::{Number, Vec2, around, direction, times, vec2};
use data::node::Node;
use std::collections::BTreeMap;
use std::f64::consts::PI;

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Piece {
    /// Nothing for gaps and turns.
    pub template: Option<Name>,
    pub angle: f64,
    /// Tiles along the wall.
    pub length: f64,
    /// Tiles that the piece is moved to the inside.
    pub indent: f64,
    /// Change of direction behind the piece.
    pub bend: f64,
}

/// A piece without a bend.
pub fn piece(template: Name, angle: f64, length: impl Number, indent: impl Number) -> Piece {
    Piece {
        template: Some(template),
        angle,
        length: length.number(),
        indent: indent.number(),
        bend: 0.0,
    }
}

/// How walls look.
#[derive(Clone, Default)]
pub struct WallStyle {
    /// Whose other buildings can be part of the wall.
    civ: Option<String>,
    pieces: BTreeMap<String, Piece>,
    curves: Vec<Piece>,
    /// Tiles that the pieces reach into each other.
    overlap: f64,
}

impl WallStyle {
    /// A style for a single map.
    pub fn new<const N: usize>(overlap: f64, pieces: [(&str, Piece); N]) -> Self {
        Self {
            overlap,
            pieces: pieces.map(|(name, piece)| (name.to_owned(), piece)).into(),
            ..Self::default()
        }
    }

    fn piece(&self, map: &RandomMap, element: &str) -> Piece {
        const QUARTER: f64 = PI / 2.0;
        let known = |element: &str| self.pieces.get(element).copied();
        if let Some(piece) = known(element) {
            return piece;
        }
        let tower = known("tower").unwrap_or_default();
        let gate = || known("gate").unwrap_or_default().length;
        let curve = self.curves.iter().rfind(|c| c.bend == QUARTER);
        match element {
            "cornerIn" => curve.copied().unwrap_or(Piece {
                angle: tower.angle + PI / 4.0,
                indent: tower.length / 4.0,
                length: 0.0,
                bend: QUARTER,
                ..tower
            }),
            "cornerOut" => match curve {
                Some(curve) => Piece {
                    angle: curve.angle + QUARTER,
                    indent: -curve.indent,
                    bend: -QUARTER,
                    ..*curve
                },
                None => Piece {
                    angle: tower.angle - PI / 4.0,
                    indent: -tower.length / 4.0,
                    length: 0.0,
                    bend: -QUARTER,
                    ..tower
                },
            },
            "entry" => Piece {
                template: None,
                length: gate(),
                ..tower
            },
            "entryTower" => {
                let watchtower = self.civ.as_ref().map(|civ| name(&format!("structures/{civ}/defense_tower")));
                let template = watchtower.or(Some("structures/palisades_watchtower"));
                Piece {
                    template,
                    indent: tower.length * -3.0,
                    length: gate(),
                    ..tower
                }
            }
            "start" => known("end").map_or(tower, |end| Piece {
                angle: end.angle + PI,
                ..end
            }),
            "end" => tower,
            _ => self.other_piece(map, element, tower),
        }
    }

    fn other_piece(&self, map: &RandomMap, element: &str, tower: Piece) -> Piece {
        let number = |text: &str| text.parse().unwrap_or(0.0);
        if let Some(length) = element.strip_prefix("gap_") {
            return Piece {
                template: None,
                angle: 0.0,
                length: number(length),
                ..tower
            };
        }
        if let Some(bend) = element.strip_prefix("turn_") {
            return Piece {
                template: None,
                bend: number(bend) * PI,
                length: 0.0,
                ..tower
            };
        }
        let first = map.civs.keys().next().map_or("", String::as_str);
        let template = name(&format!("structures/{}/{element}", self.civ.as_deref().unwrap_or(first)));
        if !map.has_template(template) {
            return tower;
        }
        let factor = if element == "outpost" || element.ends_with("_tower") {
            -3.0
        } else {
            3.5
        };
        Piece {
            template: Some(template),
            indent: tower.length * factor,
            length: 0.0,
            ..tower
        }
    }

    /// Length of all pieces in tiles.
    fn length(&self, map: &RandomMap, pieces: &[&str]) -> f64 {
        pieces
            .iter()
            .fold(0.0, |length, p| length + (self.piece(map, p).length - self.overlap))
    }
}

/// Builds walls of one style.
pub struct Walls<'a> {
    map: &'a RandomMap<'a>,
    style: &'a WallStyle,
    player: usize,
    constraint: Constraint,
}

impl RandomMap<'_> {
    pub fn has_template(&self, template: &str) -> bool {
        let plain = template.rsplit('|').next().unwrap_or(template);
        self.root.join("simulation/templates").join(format!("{plain}.xml")).exists()
    }

    /// A piece with the measures from its template.
    pub fn wall_piece(&self, template: Name) -> Piece {
        const TILE: f64 = data::map::TILE as f64;
        let data = self.template(template);
        let read = |path: &str| data.get(path).and_then(|n| n.text.trim().parse::<f64>().ok());
        if data.get("WallPiece").is_none() {
            return piece(template, PI, read("Obstruction/Static/@width").unwrap_or(0.0) / TILE, 0);
        }
        let number = |path: &str| read(path).unwrap_or(0.0);
        Piece {
            template: Some(template),
            angle: read("WallPiece/Orientation").filter(|o| *o != 0.0).unwrap_or(1.0) * PI,
            length: number("WallPiece/Length") / TILE,
            indent: number("WallPiece/Indent") / TILE,
            bend: number("WallPiece/Bend") * PI,
        }
    }

    fn wall_set(&self, template: &str, civ: &str) -> WallStyle {
        let data = self.template(template);
        let set = data.get("WallSet/Templates").cloned().unwrap_or_default();
        let read = |node: &Node, path: &str| node.text_at(path).map(|t| t.trim().replace("{civ}", civ));
        let mut style = WallStyle {
            civ: template.split('/').any(|p| p == civ).then(|| civ.to_owned()),
            ..WallStyle::default()
        };
        let kinds = [
            ("tower", "Tower"),
            ("gate", "Gate"),
            ("fort", "Fort"),
            ("long", "WallLong"),
            ("medium", "WallMedium"),
            ("short", "WallShort"),
            ("end", "WallEnd"),
        ];
        for (element, key) in kinds {
            let default = (element == "fort").then(|| format!("structures/{}/fortress", read(&data, "Identity/Civ").unwrap_or_default()));
            if let Some(template) = read(&set, key).or(default).filter(|t| self.has_template(t)) {
                style.pieces.insert(element.to_owned(), self.wall_piece(name(&template)));
            }
        }
        let curves = read(&set, "WallCurves").unwrap_or_default();
        style.curves = curves.split_whitespace().map(|t| self.wall_piece(name(t))).collect();
        style.overlap = data
            .get("WallSet/MinTowerOverlap")
            .map_or(0.0, |n| n.text.trim().parse().unwrap_or(0.0))
            * style.piece(self, "tower").length;
        style
    }

    /// Stone walls of the people of a player.
    pub fn stone_walls(&self, player: usize) -> WallStyle {
        let civ = self.civ(player);
        self.wall_set(&format!("structures/{civ}/wallset_stone"), civ)
    }

    /// Every kind of wall that some people has.
    pub fn all_walls(&self) -> Vec<WallStyle> {
        let mut known = Vec::new();
        let mut styles = Vec::new();
        for (civ, data) in self.civs {
            for set in &data.wall_sets {
                if !known.contains(&set) {
                    known.push(set);
                    styles.push(self.wall_set(set, civ));
                }
            }
        }
        styles
    }

    pub fn walls<'a>(&'a self, style: &'a WallStyle) -> Walls<'a> {
        Walls {
            map: self,
            style,
            player: 0,
            constraint: ANYWHERE,
        }
    }
}

impl Walls<'_> {
    pub fn owned_by(self, player: usize) -> Self {
        Self { player, ..self }
    }

    /// Leaves out pieces where they are not allowed.
    pub fn only_on(self, constraint: impl Into<Constraint>) -> Self {
        Self {
            constraint: constraint.into(),
            ..self
        }
    }

    fn piece(&self, element: &str) -> Piece {
        self.style.piece(self.map, element)
    }

    fn put(&self, piece: Piece, position: Vec2, angle: f64) -> Option<Object> {
        let allowed = self.map.is_tile(position) && self.constraint.allows(self.map, position.floor());
        let template = piece.template.filter(|_| allowed)?;
        self.map.place(template, self.player, position, angle)
    }

    /// Where every piece of a wall belongs, with its angle.
    fn align(&self, start: Vec2, wall: &[&str], mut angle: f64) -> Vec<(Piece, Vec2, f64)> {
        let mut position = start;
        let mut result = Vec::new();
        for (i, element) in wall.iter().enumerate() {
            let piece = self.piece(element);
            result.push((piece, position - vec2(piece.indent, 0).rotate(-angle), angle + piece.angle));
            let Some(next) = wall.get(i + 1) else { break };
            angle += piece.bend;
            let mut distance = (piece.length + self.piece(next).length) / 2.0 - self.style.overlap;
            if piece.bend != 0.0 && piece.indent != 0.0 {
                distance += piece.indent * libm::sin(piece.bend);
                position += vec2(piece.indent, 0).rotate(-angle);
            }
            position += vec2(distance, 0).rotate(-angle).perpendicular();
        }
        result
    }

    /// A wall with the first piece at the given place, which looks into the direction of the angle. It goes on to the left.
    pub fn wall(&self, start: Vec2, wall: &[&str], angle: f64) -> Vec<Object> {
        self.align(start, wall, angle)
            .into_iter()
            .filter_map(|(piece, position, angle)| self.put(piece, position, angle))
            .collect()
    }

    /// A closed wall around a center. The first piece should be the gate and looks into the direction of the angle.
    pub fn fortress(&self, center: Vec2, wall: &[&str], angle: f64) -> Vec<Object> {
        let count = wall.len() as f64;
        let first = self
            .align(vec2(0, 0), wall, 0.0)
            .iter()
            .fold(vec2(0, 0), |sum, (_, position, _)| sum - *position / count);
        let start = center + vec2(first.x, 0).rotate(-angle) + vec2(first.y, 0).perpendicular().rotate(-angle);
        self.wall(start, wall, angle)
    }

    /// How often a part of a wall is needed for a length and how much it has to be stretched for it.
    fn repeat(&self, length: f64, part: &[&str], end_with_first: bool) -> (f64, f64) {
        let part_length = self.style.length(self.map, part);
        let last = if end_with_first { self.piece(part[0]).length } else { 0.0 };
        let count = ((length - last) / part_length).ceil();
        (count, length / (count * part_length + last))
    }

    /// A straight wall that repeats some pieces. They must not have a bend.
    pub fn line(&self, start: Vec2, end: Vec2, part: &[&str], end_with_first: bool) -> Vec<Object> {
        let (count, stretch) = self.repeat(start.distance_to(end), part, end_with_first);
        let along = direction(start, end);
        let angle = along - PI / 2.0;
        let half = |piece: Piece| vec2(stretch * ((piece.length - self.style.overlap) / 2.0), 0).rotate(-along);
        let mut position = start;
        let mut objects = Vec::new();
        for element in times(count).flat_map(|_| part) {
            let piece = self.piece(element);
            position += half(piece);
            objects.extend(self.put(piece, position + vec2(0, piece.indent).rotate(-along), angle + piece.angle));
            position += half(piece);
        }
        if end_with_first {
            let piece = self.piece(part[0]);
            objects.extend(self.put(piece, position + half(piece), angle + piece.angle));
        }
        objects
    }

    /// A wall on a circle or a part of it that repeats some pieces. They must not have a bend.
    pub fn circle(&self, center: Vec2, radius: impl Number, part: &[&str], start_angle: f64, length: f64) -> Vec<Object> {
        let radius = radius.number();
        let open = length < PI * 2.0 - 0.001;
        let (count, stretch) = self.repeat(length * radius, part, open);
        let mut angle = start_angle;
        let mut objects = Vec::new();
        for element in times(count).flat_map(|_| part) {
            let piece = self.piece(element);
            let step = stretch * (piece.length - self.style.overlap) / radius;
            let middle = Vec2::average(&[around(center, radius, angle), center + vec2(radius, 0).rotate(-angle - step)]);
            let own_angle = angle + step / 2.0;
            objects.extend(self.put(piece, middle - vec2(piece.indent, 0).rotate(-own_angle), own_angle + piece.angle));
            angle += step;
        }
        if open {
            let piece = self.piece(part[0]);
            let step = stretch * piece.length / radius;
            let middle = Vec2::average(&[around(center, radius, angle), center + vec2(radius, 0).rotate(-angle - step)]);
            objects.extend(self.put(piece, middle, angle + step / 2.0 + piece.angle));
        }
        objects
    }

    /// A wall with towers at its corners, open on the first side.
    pub fn polygon(&self, center: Vec2, radius: impl Number, part: &[&str], angle: f64, corners: usize) -> Vec<Object> {
        let step = PI * 2.0 / corners as f64;
        let start = angle - step / 2.0;
        let places: Vec<Vec2> = (0..corners)
            .map(|i| center + vec2(radius, 0).rotate(-start - i as f64 * step))
            .collect();
        let tower = self.piece("tower");
        let mut objects = Vec::new();
        for (i, place) in places.iter().enumerate() {
            let inwards = direction(*place, center);
            objects.extend(self.put(tower, *place, inwards));
            if i != 0 {
                let aside = vec2(tower.length / 2.0, 0).rotate(-(inwards + step / 2.0)).perpendicular();
                objects.extend(self.line(*place - aside, places[(i + 1) % corners] + aside, part, true));
            }
        }
        objects
    }

    /// A wall with towers at its corners and sides of different length and kind, open on the first side.
    pub fn irregular_polygon(&self, center: Vec2, radius: impl Number, angle: f64, corners: usize, irregularity: f64) -> Vec<Object> {
        let radius = radius.number();
        let parts = irregular_parts(radius);
        let mut left = PI * 2.0;
        let steps: Vec<f64> = (0..corners)
            .map(|i| {
                let step = left / (corners - i) as f64 * (1.0 + self.map.random.float(-irregularity, irregularity));
                left -= step;
                step
            })
            .collect();
        let mut angle = angle - steps[0] / 2.0;
        let mut places = Vec::new();
        for i in 0..corners {
            places.push(around(center, radius, angle));
            angle += steps.get(i + 1).unwrap_or(&0.0);
        }
        let lengths: Vec<f64> = parts.iter().map(|p| self.style.length(self.map, p)).collect();
        let longest = lengths.iter().copied().fold(0.0, f64::max);
        let tower = self.piece("tower");
        let mut objects = Vec::new();
        for (i, place) in places.iter().enumerate() {
            let next = (i + 1) % corners;
            let inwards = direction(*place, center);
            objects.extend(self.put(tower, *place, inwards));
            if i == 0 {
                continue;
            }
            let length = place.distance_to(places[next]);
            let count = (length / longest).ceil();
            let fitting = lengths.iter().enumerate().map(|(p, l)| (p, count * l)).filter(|(_, l)| *l > length);
            let best = fitting.reduce(|best, other| if other.1 < best.1 { other } else { best });
            let Some((best, _)) = best else { continue };
            let start = *place - vec2(tower.length / 2.0, 0).perpendicular().rotate(-(inwards + steps[i] / 2.0));
            let end = places[next] + vec2(tower.length / 2.0, 0).rotate(-(inwards + steps[next] / 2.0) - PI / 2.0);
            objects.extend(self.line(start, end, &parts[best], false));
        }
        objects
    }

    /// An irregular closed wall with a tower at every corner and a gate in every third side.
    pub fn circuit(&self, center: Vec2, radius: impl Number) -> Vec<Object> {
        let corners = self.circuit_corners(radius.number());
        let count = corners.len();
        let tower = self.piece("tower");
        let mut objects = Vec::new();
        for i in 0..count {
            let (start, end) = (center + corners[i], center + corners[(i + 1) % count]);
            let side = self.piece(if (i + 1) % 3 == 0 { "gate" } else { "long" });
            let angle = direction(start, end);
            objects.extend(self.put(
                side,
                around(start, start.distance_to(end) / 2.0, angle),
                angle - PI / 2.0 + side.angle,
            ));
            let across = direction(center + corners[(i + count - 1) % count], end);
            objects.extend(self.put(tower, start, across - PI / 2.0 + tower.angle));
        }
        objects
    }

    /// Corners of an irregular wall that closes as well as possible.
    fn circuit_corners(&self, radius: f64) -> Vec<Vec2> {
        const IRREGULARITY: f64 = 0.5;
        let start = self.map.random.angle();
        let mut place = vec2(radius, 0).rotate(-start);
        let mut angle = start;
        let step = self.style.length(self.map, &["long", "tower"]);
        let mut best = (1000.0, Vec::new());
        for _ in 0..100 {
            if best.0 <= self.style.overlap {
                break;
            }
            let mut corners: Vec<Vec2> = Vec::new();
            loop {
                let indent = self.map.random.float(-IRREGULARITY * step, IRREGULARITY * step);
                let next = vec2(radius + indent, 0).rotate(-angle - step / radius);
                place += vec2(step, 0).rotate(-direction(place, next));
                angle = direction(vec2(0, 0), place);
                corners.push(place);
                let gap = corners[0].distance_to(place);
                if corners.len() > 3 && gap < step {
                    if step - gap < best.0 {
                        best = (step - gap, corners);
                    }
                    break;
                }
            }
        }
        best.1
    }
}

/// Parts for the sides of irregular walls: single pieces and gates with more and more wall around them.
fn irregular_parts(radius: f64) -> Vec<Vec<&'static str>> {
    let mut parts = vec![
        vec!["short"],
        vec!["medium"],
        vec!["long"],
        vec!["gate", "tower", "short"],
        vec!["gate"],
    ];
    for wall in ["long", "medium"] {
        let mut part = vec!["gate"];
        for i in times(radius) {
            part = if i % 2 == 0 {
                [part, vec!["tower", wall]].concat()
            } else {
                [vec![wall, "tower"], part].concat()
            };
            parts.push(part.clone());
        }
    }
    parts
}
