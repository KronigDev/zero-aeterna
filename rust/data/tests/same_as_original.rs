//! Compares every template with the values that the original game calculated itself.
//! The reference comes from tools/reference/export_mod and is only present on development machines.
use data::node::Node;
use data::templates::Templates;
use rayon::prelude::*;
use serde_json::Value;
use std::path::Path;

/// Collects the differences between our node and the original's script value.
fn compare(path: &str, ours: Option<&Node>, original: Option<&Value>, differences: &mut Vec<String>) {
    let empty = |n: &Node| n.children.is_empty() && n.text.is_empty();
    match (ours.filter(|n| !empty(n)), original) {
        (None, None) => {}
        (Some(n), Some(Value::String(s))) if n.children.is_empty() => {
            if n.text != *s {
                differences.push(format!("{path}: '{}' instead of '{s}'", n.text));
            }
        }
        (Some(n), Some(Value::Object(o))) if !n.children.is_empty() => {
            let text = o.get("_string").and_then(Value::as_str).unwrap_or("");
            if n.text != text {
                differences.push(format!("{path}: '{}' instead of '{text}'", n.text));
            }
            for (name, child) in &n.children {
                compare(&format!("{path}/{name}"), Some(child), o.get(name), differences);
            }
            for name in o.keys().filter(|k| *k != "_string" && !n.children.contains_key(*k)) {
                differences.push(format!("{path}/{name}: missing"));
            }
        }
        (n, o) => differences.push(format!("{path}: {n:?} instead of {o:?}")),
    }
}

#[test]
fn every_template_has_the_same_values() {
    let folder = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/simulation/templates");
    let reference = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../reference/templates.json");
    if !reference.exists() {
        eprintln!("skipped: {} does not exist", reference.display());
        return;
    }
    let original: serde_json::Map<String, Value> = serde_json::from_slice(&std::fs::read(reference).unwrap()).unwrap();
    let templates = Templates::new(folder);
    let names = templates.names().unwrap();
    assert_eq!(names.iter().filter(|n| !original.contains_key(*n)).collect::<Vec<_>>(), Vec::<&String>::new());
    assert_eq!(names.len(), original.len());
    let differences: Vec<String> = names
        .par_iter()
        .flat_map(|name| {
            let mut differences = Vec::new();
            match templates.load(name, &mut Vec::new()) {
                Ok(node) => compare(name, Some(&node), original.get(name), &mut differences),
                Err(e) => differences.push(format!("{name}: {e}")),
            }
            differences
        })
        .collect();
    assert!(differences.is_empty(), "{} differences, for example:\n{}", differences.len(), differences[..differences.len().min(20)].join("\n"));
    println!("{} templates are identical", names.len());
}
