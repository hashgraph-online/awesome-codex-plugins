# Acoustic Emission Sensing

Use this reference for acoustic emission (AE) measurements in thermal-fluid experiments: boiling, condensation, two-phase flow, cavitation, and heat-transfer surfaces. It covers hit-based features, time-driven features (RMS and ASL), acquisition settings, checks of hit data against continuous waveforms, AE methods figures, and the wording of AE methods. Pair it with [experimental-design-and-uncertainty.md](experimental-design-and-uncertainty.md) for the measurement model and uncertainty budget.

## State The Physics First

Name the source process before the signal features: bubble nucleation, growth, departure, collapse, coalescence, slug passage, cavitation, or flow noise. AE features are indirect. Pair them with a direct observation of the source, such as high-speed imaging, pressure, or wall temperature, before a feature is read as a physical quantity. Use *indicates* or *is consistent with* for a link between an AE feature and a bubble process unless the pairing is direct. When AE features and bubble quantities all increase with heat flux, test a tracking claim against the heat flux itself; see [Evidence Checks During Compression](technical-writing-analysis.md#evidence-checks-during-compression).

## Hit-Based Features

Define each feature in the methods. Vendors, standards, and papers use different conventions.

| Term | Working definition | Check |
| --- | --- | --- |
| Threshold | Fixed (or floating) detection level in dB_AE, where 0 dB_AE is 1 µV at the sensor before preamplification. 38 dB_AE is 79.4 µV. | State fixed or floating, and the value per channel. |
| AE hit | One signal detected and measured on one channel: it starts at the first threshold crossing and ends when no crossing occurs for the hit definition time. | Define it in the text before using "AE hit rate". |
| Hit start | First threshold crossing of either polarity, positive-going or negative-going (MISTRAS timing note). | Do not assume the positive side. A hit can start mid-burst when the lockout ends. |
| Amplitude | Peak excursion of the hit in dB_AE, of either polarity, as selected by the peak definition time. | Compare with the largest absolute voltage of the hit. |
| Rise time | First threshold crossing to the peak. | Short false rise times appear when a burst begins inside the lockout. |
| Duration | First to last threshold crossing of the hit. | A hit cut at the maximum duration has a truncated duration. |
| AE counts | Threshold-crossing pulses within the hit ("ringdown counts"). Manuals and ISO 12716 do not state the polarity or whether both sides are halved. | Test the convention against the continuous waveform (below). |
| Counts to peak | Counts from the hit start to the peak. | Follows the same convention as counts. |
| Average frequency | AE counts divided by duration, in kHz. It sees only the oscillations above the threshold. | Inherits the count convention. |
| Frequency centroid | First moment of the hit spectrum, Σ f_k\|X_k\| / Σ \|X_k\| over f_k > 0. | Magnitude or power weighting changes the value. Verify which one the software uses. |
| Energy, signal strength | Rectified-signal integrals; units and reference gains vary by vendor. | Report the reference gain. |

Rates are counts of discrete detections, not periodic phenomena. Give the AE hit rate (hits per second) and the AE count rate (counts per second) in s^-1, not Hz. The SI Brochure reserves the hertz for periodic phenomena. The AE count rate equals the hit rate times the mean counts per hit, so it combines how often transients occur with how strong each one is.

## Time-Driven Features: RMS And ASL

The RMS and the average signal level (ASL) describe the continuous signal, including emission that stays below the threshold. The MISTRAS manuals (AEwin and AEwin64) define them as follows:

- **RMS:** root-mean-square voltage over a software-programmable time constant, referred to the input of the signal-processing board, after the preamplifier. It is given in volts.
- **ASL:** the RMS converted to the dB_AE scale, where 0 dB_AE is 1 µV at the sensor before any amplification.

The software records both as hit features, read when a hit occurs, and as time-driven data at a fixed rate whether or not a hit occurs. The time-driven ASL depends on neither the detection threshold nor the hit timing. It can therefore test whether a trend in the hit features comes from the source or from the threshold and dead time, such as the hit-rate plateau under Timing Parameters.

- **Time constant.** It sets how fast the RMS and ASL follow a change in the signal. A step in the input takes about one time constant to register. AEwin allows 10 to 1000 ms in 10 ms steps, and the EasyAE default is 500 ms. Report it with the time-driven rate, which can be set from 10 ms to 1800 s.
- **Statistics.** Time-driven records closer together than the time constant are not independent samples. Summarize a state over intervals longer than the time constant (see Statistics And Error Bars).
- **Resolution.** EasyAE stores the ASL in 0.1 dB steps and the time-driven RMS in 0.2 mV steps at the board input. For low signal levels, use the ASL.
- **Absolute level.** dB_AE is the scale of the peak amplitude. Before quoting an ASL as an RMS voltage in µV, compare it with the RMS of the calibrated continuous stream (step 2 under the waveform checks), averaged with the same time constant. An offset near 3.0 dB, or 20 log10 √2, is consistent with the ASL expressing the RMS as the amplitude of a sine with the same RMS. In one EasyAE data set, the recorded ASL sat about 2.9 dB above the stream RMS on both sensors. Treat that as a lab observation and re-test it on each system. A constant offset changes neither trends nor rank correlations.
- **Wording.** Follow the vendor definition and name the scale, for example: "The ASL is the root-mean-square voltage of the sensor signal, averaged with a [value] ms time constant and converted to the dB_AE scale of the peak amplitude [vendor manual]." Do not write it as 20 log10 of the RMS in µV unless the check above confirms it.

## Timing Parameters

The timing parameters decide how a burst becomes one hit, several hits, or none. They set the dead time between hits.

- **Hit definition time (HDT).** The hit closes after the HDT passes with no threshold crossing. Too short splits one event into several hits; too long merges two events. Common vendor ranges: about 100-200 µs in damped non-metals and small specimens, and about 400-2000 µs in metals and reverberant structures.
- **Hit lockout time (HLT).** Dead time after the hit closes. Crossings during it are ignored. A burst that begins during the HLT is measured only from the HLT expiry, giving false short rise times and a late start. Vendors suggest HLT equal to the HDT or the minimum the system allows.
- **Peak definition time (PDT).** An excursion becomes the peak if no larger one follows within the PDT. The usual setting is half the HDT, which captures the largest peak.
- **Maximum duration.** The hit ends at this length without waiting for the HDT. Only the HLT follows it.

The dead time after an ordinary hit is HDT + HLT. After a hit cut at the maximum duration, it is the HLT alone. A sensor that is inside a hit or its closing interval cannot open a new hit. At high activity, the recorded hit rate therefore saturates and can fall even as the source becomes more active, as hits grow longer. Before reading a hit-rate plateau as physics, compute each sensor's busy fraction from the hit file: Σ min(duration + closing interval, time to the next hit) divided by the window. Report it next to the plateau.

## Record The Acquisition Settings

Read the settings from the acquisition software's own report. Do not decode them from a binary data file. A decoded value can match one check by coincidence. For example, the smallest gap between hits may come from a special class, such as hits cut at the maximum duration, rather than from every hit.

- MISTRAS AEwin64 (EasyAE): **Post Analysis -> Create Reports -> Report**, then choose the .DTA file. The report lists the per-channel hardware setup: threshold type and value, preamplifier gain, analog filter band, sample rate, waveform pre-trigger and length, PDT, HDT, HLT, and maximum duration. The timing values are in µs and the maximum duration is in ms.
- The report may omit the time-driven rate and the RMS/ASL time constant. Read them in the hardware setup dialog, on the data-set page, under Constants. In EasyAE V1.00 .DTA files, the hardware-setup message (ID 42) holds the time-driven rate in ms as sub-record 102. In one lab's files, sub-record 103 held 500, the EasyAE default time constant. The AEwin64 data-file appendix lists ID 103 as not used, so confirm the value in the dialog before reporting it.
- Confirm the settings against the hit file. After ordinary hits, the gap from a hit's last crossing to the next hit's start should never fall below HDT + HLT. After hits cut at the maximum duration, it should never fall below the HLT.

Report per channel: sensor model and resonance or band, couplant and mounting, preamplifier gain, analog filter band, threshold, sample rate, PDT, HDT, HLT, maximum duration, time-driven rate and RMS/ASL time constant when RMS or ASL is reported, waveform or stream settings, and the sensor verification, such as a pencil-lead break (Hsu-Nielsen source) at a stated distance.

## Check Hit Features Against The Continuous Waveform

When the system streams continuous waveforms, test the feature definitions on the data instead of assuming them.

1. Align the clocks. The stream and the hit file can differ by a few samples. Fit the lag as the median offset over many hits.
2. Convert ADC counts to µV at the sensor through the hit amplitudes: use the median ratio of the stream peak to 10^(AMP/20) over a few hundred hits.
3. Re-detect hits on the stream with the recorded threshold and timing. Compare counts, start times, durations, and rates with the hit file. Run the comparison for each trigger rule, such as |V| versus +V only.
4. Test the count convention on the hits where the candidates disagree, such as hits with unequal positive and negative excursions. Candidates:
   - crossings of one side only;
   - one count per oscillation that exceeds either side;
   - half the excursions beyond ±threshold of both sides, rounded up.
   Count an excursion once until the signal returns through zero, so that noise near the threshold does not double-count. In one EasyAE data set, the halved two-sided rule matched best. Treat that as a lab observation, not a vendor definition, and re-test it on each system.
5. Check the amplitude and rise time against the largest absolute voltage of each hit. A short PDT can select an early peak.

A wrong timing parameter shows up as a rate mismatch, and as "unused" threshold excursions just before recorded hit starts. Fix the settings before explaining the mismatch with noise or gain.

## AE Methods Figures

- Show a raw waveform window with the recorded hits shaded from first to last crossing. Shade every hit that overlaps the window, including long hits that start before it.
- Show one hit with:
  - numbered threshold crossings on both sides, and the resulting count;
  - rise, duration, and amplitude arrows with filled heads and dashed guide lines;
  - the HDT and HLT shaded after the hit.
- Choose the example hit with the definitions as explicit criteria:
  - a quiet span before the start;
  - the channel armed at the start;
  - the first crossing at the recorded start;
  - features that match the waveform;
  - counts equal to the convention;
  - no other hit inside the plotted span.
  A reader checks the definitions against the figure literally.
- Add a spectrogram, with a perceptually uniform colormap such as viridis, or the hit spectrum only when a reported result is computed from it. A methods panel that no result uses raises questions the paper does not answer.

## Statistics And Error Bars

Hit-level features (amplitude, counts, duration, centroid) are right-skewed and are not independent across hits. Report per-state values with the statistic, the sampled unit, and the number of hits or intervals:

- For rates and time-driven features such as the ASL, use equal sub-intervals that tile the state window, each longer than the RMS/ASL time constant, and give the mean and standard deviation over the intervals.
- For per-hit features, give the mean over the hits with their standard deviation, or the median with the interquartile range. Use one convention per document.

Pool sensors the same way for every feature and state how, for example by summing hits and counts over the pair and averaging per-hit features.

## Standards To Cite

Check the current edition before citing.

- ISO 12716, Non-destructive testing - Acoustic emission inspection - Vocabulary.
- ASTM E1316, Standard Terminology for Nondestructive Examinations, the acoustic emission section.
- ASTM E976, Standard Guide for Determining the Reproducibility of Acoustic Emission Sensor Response.
- ASTM E650/E650M, Standard Guide for Mounting Piezoelectric Acoustic Emission Sensors.
- ASTM E750, Standard Practice for Characterizing Acoustic Emission Instrumentation.
- ASTM E2374, Standard Guide for Acoustic Emission System Performance Verification.
- EN 13554, Non-destructive testing - Acoustic emission testing - General principles.
- BIPM, The International System of Units (SI Brochure), 9th edition, for hertz versus s^-1.

Vendor documentation (MISTRAS AEwin64 user manual and its appendix on the AE timing parameters) defines the timing parameters, the hit start, and the RMS and ASL. Cite it for the settings and the time-driven features, and cite a standard or the measured check for each feature definition.

## Practical Notes: MISTRAS AEwin And EasyAE

Lab experience; confirm with the vendor.

- AEwin64 for EasyAE is a separate package from the older AEwin for the USB AE Node. It installs from a USB stick shipped with the hardware, and is not a public download.
- Opening the software needs the USB license key, even for post-processing existing .DTA files, unless the vendor issues a license file.
- AEwin64 has opened .DTA files recorded with the USB AE Node.
- The older AEwin manual defines counts, duration, rise time, and amplitude without a polarity. Do not cite it for the count convention.
