//! The basic steps of every script: areas and groups at random or fixed places.
use crate::area::Area;
use crate::class::TileClass;
use crate::constraint::{ANYWHERE, Constraint};
use crate::group::Group;
use crate::map::{Object, RandomMap};
use crate::painter::{Painter, cover, mark, unmark};
use crate::placer::{CenteredPlacer, Limits, Placer, by_height};
use crate::terrain::Terrain;
use crate::vector::{Number, Vec2, times};

/// How many things are wanted: a number or a number together with how many failures are allowed for each of them.
pub trait Amount {
    /// Wanted things and allowed failures.
    fn limits(self) -> (f64, f64);
}

impl<N: Number> Amount for N {
    fn limits(self) -> (f64, f64) {
        (self.number(), self.number() * 10.0)
    }
}

impl<N: Number, R: Number> Amount for (N, R) {
    fn limits(self) -> (f64, f64) {
        (self.0.number(), self.0.number() * self.1.number())
    }
}

/// Repeats until there is enough or too much has failed.
fn retry<T>(amount: impl Amount, mut attempt: impl FnMut() -> Option<T>) -> Vec<T> {
    let (wanted, allowed) = amount.limits();
    let mut results = Vec::new();
    let mut failed = 0;
    while (results.len() as f64) < wanted && f64::from(failed) <= allowed {
        match attempt() {
            Some(result) => results.push(result),
            None => failed += 1,
        }
    }
    results
}

impl RandomMap<'_> {
    /// Any tile of any of the areas, nothing if all of them are empty.
    fn place_in(&self, areas: &[Area]) -> Option<impl Fn() -> Vec2> {
        let areas: Vec<Area> = areas.iter().filter(|a| !a.is_empty()).cloned().collect();
        (!areas.is_empty()).then_some(move || *self.random.pick(self.random.pick(&areas).points()))
    }

    /// Paint one area. It is empty if there is no room for it.
    pub fn create_area(&self, placer: impl Placer, painter: impl Painter, constraint: impl Into<Constraint>) -> Area {
        let area = Area::new(placer.place(self, &constraint.into()).unwrap_or_default());
        if !area.is_empty() {
            painter.paint(self, &area);
        }
        area
    }

    fn create_areas_at(
        &self,
        place: impl Fn() -> Vec2,
        placer: impl CenteredPlacer,
        painter: impl Painter,
        constraint: Constraint,
        amount: impl Amount,
    ) -> Vec<Area> {
        retry(amount, || {
            let area = Area::new(placer.place_around(self, place(), &constraint)?);
            painter.paint(self, &area);
            Some(area)
        })
    }

    /// Paint areas at random places.
    pub fn create_areas(
        &self,
        placer: impl CenteredPlacer,
        painter: impl Painter,
        constraint: impl Into<Constraint>,
        amount: impl Amount,
    ) -> Vec<Area> {
        self.create_areas_at(|| self.random_place(false), placer, painter, constraint.into(), amount)
    }

    /// Paint areas at random places of the given areas.
    pub fn create_areas_in(
        &self,
        areas: &[Area],
        placer: impl CenteredPlacer,
        painter: impl Painter,
        constraint: impl Into<Constraint>,
        amount: impl Amount,
    ) -> Vec<Area> {
        let Some(place) = self.place_in(areas) else { return Vec::new() };
        self.create_areas_at(place, placer, painter, constraint.into(), amount)
    }

    /// Place a group around a fixed place.
    pub fn place_group(&self, group: &Group, center: Vec2, constraint: impl Into<Constraint>) -> Option<Vec<Object>> {
        group.place(self, center, &constraint.into())
    }

    /// Place a number of groups at random places.
    pub fn place_groups(&self, group: &Group, constraint: impl Into<Constraint>, amount: impl Amount) -> Vec<Vec<Object>> {
        let constraint = constraint.into();
        retry(amount, || group.place(self, self.random_place(true), &constraint))
    }

    /// Place a number of groups at random places of the given areas.
    pub fn place_groups_in(
        &self,
        areas: &[Area],
        group: &Group,
        constraint: impl Into<Constraint>,
        amount: impl Amount,
    ) -> Vec<Vec<Object>> {
        let Some(place) = self.place_in(areas) else { return Vec::new() };
        let constraint = constraint.into();
        retry(amount, || group.place(self, place(), &constraint))
    }

    /// Try to place a group at this many random places. Wherever it does not fit there is nothing.
    pub fn scatter(&self, group: &Group, constraint: impl Into<Constraint>, tries: impl Number) {
        let constraint = constraint.into();
        times(tries).for_each(|_| drop(group.place(self, self.random_place(true), &constraint)));
    }

    /// Try to place a group at this many random places of the given areas.
    pub fn scatter_in(&self, areas: &[Area], group: &Group, constraint: impl Into<Constraint>, tries: impl Number) {
        let Some(place) = self.place_in(areas) else { return };
        let constraint = constraint.into();
        times(tries).for_each(|_| drop(group.place(self, place(), &constraint)));
    }

    /// Cover everything in a range of heights with a terrain.
    pub fn cover_heights(&self, min: impl Number, max: impl Number, limits: Limits, terrain: impl Into<Terrain>) -> Area {
        self.create_area(by_height(min, max, limits), cover(terrain), ANYWHERE)
    }

    /// Add everything in a range of heights to a class.
    pub fn mark_heights(&self, min: impl Number, max: impl Number, limits: Limits, class: TileClass) -> Area {
        self.create_area(by_height(min, max, limits), mark(class), ANYWHERE)
    }

    /// Remove everything in a range of heights from a class.
    pub fn unmark_heights(&self, min: impl Number, max: impl Number, limits: Limits, class: TileClass) -> Area {
        self.create_area(by_height(min, max, limits), unmark(class), ANYWHERE)
    }
}
