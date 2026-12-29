//! An area is a set of tiles.
use crate::vector::Vec2;
use std::rc::Rc;

#[derive(Clone)]
pub struct Area(Rc<Tiles>);

struct Tiles {
    points: Vec<Vec2>,
    /// Smallest coordinates and extent of the part of the map that `inside` covers.
    corner: (i32, i32),
    extent: (i32, i32),
    inside: Vec<bool>,
}

impl Area {
    pub fn new(points: Vec<Vec2>) -> Self {
        if points.is_empty() {
            return Self(
                Tiles {
                    points,
                    corner: (0, 0),
                    extent: (0, 0),
                    inside: Vec::new(),
                }
                .into(),
            );
        }
        let (min, max) = crate::vector::bounding_box(&points);
        let corner = (min.x as i32, min.y as i32);
        let extent = (max.x as i32 - corner.0 + 1, max.y as i32 - corner.1 + 1);
        let mut inside = vec![false; (extent.0 * extent.1) as usize];
        for point in &points {
            inside[((point.x as i32 - corner.0) * extent.1 + point.y as i32 - corner.1) as usize] = true;
        }
        Self(
            Tiles {
                points,
                corner,
                extent,
                inside,
            }
            .into(),
        )
    }

    pub fn points(&self) -> &[Vec2] {
        &self.0.points
    }

    pub fn is_empty(&self) -> bool {
        self.0.points.is_empty()
    }

    pub fn contains(&self, at: Vec2) -> bool {
        self.contains_tile(at.x as i32, at.y as i32)
    }

    pub(crate) fn contains_tile(&self, x: i32, y: i32) -> bool {
        let (x, y) = (x - self.0.corner.0, y - self.0.corner.1);
        x >= 0 && y >= 0 && x < self.0.extent.0 && y < self.0.extent.1 && self.0.inside[(x * self.0.extent.1 + y) as usize]
    }

    /// Smallest coordinates and extent.
    pub(crate) fn bounds(&self) -> ((i32, i32), (i32, i32)) {
        (self.0.corner, self.0.extent)
    }

    /// The tiles at its border. For every place outside the closest tile of the area is one of them.
    pub fn border(&self) -> Self {
        let inside = |x: f64, y: f64| self.contains_tile(x as i32, y as i32);
        let is_border = |p: &&Vec2| !(inside(p.x - 1.0, p.y) && inside(p.x + 1.0, p.y) && inside(p.x, p.y - 1.0) && inside(p.x, p.y + 1.0));
        Self::new(self.points().iter().filter(is_border).copied().collect())
    }

    pub fn closest_point_to(&self, place: Vec2) -> Option<Vec2> {
        self.points()
            .iter()
            .copied()
            .min_by(|a, b| a.distance_to_squared(place).total_cmp(&b.distance_to_squared(place)))
    }
}
