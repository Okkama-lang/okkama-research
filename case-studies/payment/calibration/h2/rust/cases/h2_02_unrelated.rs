#[path = "../model.rs"]
mod model;
use model::{Payment, observe};

fn main() {
    let before = Payment::authorized();
    let current = std::cell::RefCell::new(before);
    let next = current.borrow().capture(100).unwrap();
    current.replace(next);
    current.borrow().summary();
    observe("current", &current.borrow());
}
