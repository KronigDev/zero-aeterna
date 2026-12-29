//! Every kind of object that the random maps place, in all their landscapes: `cargo run --release -p maps --example used`.
#[path = "../tests/common/mod.rs"]
#[allow(dead_code)]
mod common;
use common::{choices, create, request};
use rayon::prelude::*;
use std::collections::BTreeMap;

fn main() {
    let every: Vec<(&str, usize)> = maps::scripts().flat_map(|script| {
        let most = choices(script).iter().map(|(_, all)| all.len()).max().unwrap_or(1).max(2);
        (0..most).map(move |number| (script, number))
    }).collect();
    let found: Vec<(String, String)> = every.par_iter().flat_map_iter(|&(script, number)| {
        let map = create(&request(script, 192, 4, number)).unwrap_or_else(|e| panic!("{script}: {e}"));
        map.objects.into_iter().map(move |o| (o.template, script.to_owned())).collect::<BTreeMap<_, _>>()
    }).collect();
    for (kind, script) in found.into_iter().collect::<BTreeMap<_, _>>() {
        println!("{kind}\t{script}");
    }
}
