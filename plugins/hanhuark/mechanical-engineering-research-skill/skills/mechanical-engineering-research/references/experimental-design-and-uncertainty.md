# Experimental Design And Uncertainty

Use this reference for thermal-fluid experiments, multimodal diagnostics, measurement planning, uncertainty budgets, repeatability, and evidence readiness.

## Start With The Measurement Model

Define the output quantity as a function of measured and assigned inputs before selecting instruments or test points. Record each input's units, range, resolution, calibration source, uncertainty component, time response, and expected covariance.

Use [symbol-unit-convention-ledger.csv](../assets/templates/symbol-unit-convention-ledger.csv) to keep the experiment, analysis code, equations, tables, and figures aligned.

## Plan The Experiment

1. State the hypothesis, mechanism, baseline, controls, independent variables, response variables, and pass/fail evidence.
2. Define geometry, working fluid, materials, surface condition, pressure, temperature, heat/load path, flow regime, and safety envelope.
3. Place sensors to resolve the measurement equation and dominant gradients without creating unacceptable disturbance.
4. Set sampling rate and bandwidth from the fastest relevant physical process and sensor response.
5. Define synchronization, trigger, clock drift, registration, and latency for multimodal measurements. For acoustic emission, also record the threshold, filter band, and hit timing parameters; see [acoustic-emission-sensing.md](acoustic-emission-sensing.md).
   - For each modality, record the clock source, trigger, offset and how it was found, drift, record duration, and analysis window. Compare each record's duration with the window it is paired with.
   - Name the timing relation the records support. `Synchronized` needs a common trigger or a measured clock offset with a stated uncertainty. Post hoc alignment of wall clocks is `time-aligned`, with its method and uncertainty. Records matched only by set point are `paired by operating state`. When one modality covers milliseconds of a window that lasts seconds, the records support a comparison of state means, not of time histories.
6. Define startup, conditioning or degassing, dwell time, steady-state/transient windows, shutdown, repeats, and failure criteria.
   - Define a steady window from the response variables, such as wall temperature, pressure, and flow rate, not from a constant control input. Report the drift across each window, and analyze a window that fails the criterion as transient. The last holds before dryout or critical heat flux are the usual failures.
7. Use randomization or blocking where order, batch, ambient condition, sample, or operator can confound the result.
8. Prevent pseudoreplication. Distinguish frames or samples within one run from independent runs, specimens, or facilities.

Use a staged DOE: validate one data-rich baseline, test single-mechanism hypotheses, add physically motivated interactions, then use broader response surfaces or optimization.

## Uncertainty Budget

Separate:

- calibration and resolution uncertainty;
- repeatability and run-to-run variability;
- drift, synchronization, alignment, and sampling effects;
- property, geometry, and boundary-condition uncertainty;
- data-reduction and correction uncertainty;
- model-form or correlation uncertainty;
- scenario sensitivity that is not a probability distribution.

Propagate uncertainty through the measurement equation using a stated method. Include covariance when inputs are correlated. State coverage factor and confidence interpretation only when justified. Report uncertainty in the final output quantity, not only for individual instruments.

Do not call arbitrary parameter ranges confidence intervals or probabilities. Use terms such as sensitivity range, scenario envelope, or assumption-stress range when no statistical distribution has been established.

## Thermal-Fluid Evidence Gates

Check as applicable:

- calibration traceability, resolution, response time, and sensor placement;
- heat loss, contact resistance, background noise, parasitic conduction, and energy balance. Close the balance for each state and read the sign pattern of the residuals: a loss fraction leaves residuals of one sign that grow with temperature, while residuals that change sign with flow rate point to a sensor offset or placement;
- flow development, pressure-drop correction, fluid properties, and reference state;
- emissivity, spatial calibration, optical distortion, and conduction spreading for IR or imaging;
- sensor coupling, trigger definition, filtering, windowing, and frequency response for acoustic data;
- frame rate, exposure, depth of field, segmentation validity, tracking continuity, and event timing for video;
- repeated tests, independent samples, outliers, missing data, and raw-data retention.

Before a quantitative cross-modal claim, verify synchronization and coordinate registration with evidence. Before an instance-level computer-vision claim, verify held-out annotation quality and failure cases.

### Spatial Scale And Measurement Region

Set the image scale from a calibration target or a known in-plane length. When a geometric feature must serve instead, identify its physical surfaces from the design drawing and the rig builder, not from image brightness. In backlit or side-view images, bright and dark bands often mark windows, blocks, or diffusers rather than the fluid passage, and a scale taken from them can be wrong several-fold while every downstream number still reproduces.

Check a candidate scale before using it:

1. Read the camera or software metadata for a stored scale.
2. Compute the field of view the scale implies and the size of every recognizable object in the frame, such as clamps, wires, sensor spacing, or the heated length, and compare each with the drawing.
3. Locate the phenomenon. If the second phase never enters most of the claimed passage, even at the highest load, the band is not the passage.
4. Look for confinement, such as bubbles or drops flattened against a boundary.
5. Measure the candidate boundaries on many frames, including frames with no second phase, and report their spread.
6. Send the rig builder a labeled raw frame with the candidate boundaries, and keep the scale provisional until they confirm it.

Synthetic example: a side-view study of boiling on a 0.25 mm wire sets the scale from a 60-pixel bright halo, giving 4.2 µm per pixel. That scale implies a 4.3 mm field of view, yet the frame shows both bus-bar clamps, which the drawing places 30 mm apart. The dark wire core spans 9 pixels, giving 28 µm per pixel, and the mean departure diameter moves from 0.08 mm to 0.53 mm.

Normalize an area or coverage fraction by the region the phase can occupy, such as the fluid passage located in each recording, not by a fixed image window that includes walls or margins.

## Reporting

State the number and level of independent replicates, measurement equation, calibration, uncertainty method, corrections, analysis windows, exclusions, and raw-data provenance. Distinguish repeatability within a setup from reproducibility across operators, facilities, or instruments.

Reconcile each facility parameter in the paper, such as a dimension, the working fluid, the heated or wetted area, or the heat-loss method, with the facility's prior papers, the operators' notes, and the dataset record. Have the rig builder resolve each difference in writing before submission, since each one scales the derived quantities.

Carry each condition flag in the operators' notes, such as incomplete degassing, a loose sensor, or a clock fault, into the methods or the exclusions. Explain each count mismatch across modalities, for example 14 videos, 13 matched pressure states, and 12 states with a defined film thickness.
