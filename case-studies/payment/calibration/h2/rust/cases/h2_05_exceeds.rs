#[path = "../model.rs"]
mod model;
use model::{Payment, observe};

fn main() {
    let before = Payment::authorized();
    use model::CaptureError;
    let current = &before;
    match current.capture(101) {
        Ok(after) => {
            observe("current", &after);
            observe("audit", &before);
        }
        Err(CaptureError::ExceedsRemaining) => {
            println!("rejected exceeds_remaining");
            observe("current", &current);
        }
        Err(unexpected) => panic!("unexpected domain error: {unexpected:?}"),
    }
}
