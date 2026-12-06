# Δ1 typed public control streams

These are unfiltered stdout/stderr and status of the 16 released-calibration runs against scaffold source at `34ec59372bd73ca0efed04d3fbe66b640bf0d3c4`.
Use the complete pinned Okkama and Sparrow 0.7.4 archive and that source checkout's `case-studies/payment/scaffold-delta1`. There, for each arm S/A, run:

- Smoke or delta1: format/check/build `arms/ARM.ok scaffold.ok consumer.ok controls/CONTROL.ok`.
- Visible or muted observer: format/check/build `arms/ARM.ok scaffold.ok exact-observer.ok controls/observe.ok controls/observer-PRESENTATION.ok`.
- Verify each SPB with `sparrow check`; run each with `SPARROW_CORE_INTERPRET=0` and `=1`, capturing both streams and status. Compare to the pinned expected files according to `run.sh` and `run-observers.sh`; observer-marked stderr is intentionally nonempty.
- Check stored stream/exit hashes with `sha256sum -c RECEIPTS.sha256`. Keep streams distinct; never infer business effects from recorder output alone.
