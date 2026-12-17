# Expert Review – Rob Dwyer-Joyce and Martin Priest – Tribology / Wear

> Status: Two expert contributions received – technical analysis in progress.  
> Related task: [#36 – Expert collaboration](https://github.com/V-Twin-EIP/V-Twin/issues/36)  
> Related technical issue: [#4 – Validation protocol and reference datasets](https://github.com/V-Twin-EIP/V-Twin/issues/4)

## 1. Expert information

| Field | Details |
|---|---|
| Initial contact | Prof. Rob Dwyer-Joyce |
| Institution | University of Sheffield |
| Specialty | Tribology, piston ring–liner lubrication, friction and oil-film measurement |
| Second contributor | Prof. Martin Priest |
| Professional positions | Principal Consultant at ESR Technology; Visiting Professor at the University of Leeds; Honorary Professor at the University of Sheffield; Visiting Professor at the University of Lancashire |
| Specialty | Tribology, friction, lubrication and wear modelling |
| Contact owner | Pacien |
| Initial contact date | 2026-11-17 |
| First response received | 2026-11-19 |
| Second response received | 2026-12-15 |
| Contact method | Email |
| Topic | Independent validation of the piston ring–cylinder liner friction and wear model |

## 2. Initial request

### Context

We are a team of five students at Epitech developing V-Twin, an open-source engine digital twin. The project combines a software model that simulates engine behaviour and estimates wear with a digital twin profile fed by real measurements from a reference engine.

### Question sent

For a model of friction and wear at the piston ring–cylinder liner interface, which experimental measurements would you recommend using as independent references to validate the model? In particular, would oil-film thickness and friction force be suitable measurements, and what operating conditions should be considered?

We are particularly interested in understanding how to select reliable reference measurements for our planned comparison of two oils.

## 3. Expert responses

### 3.1 First response – Prof. Rob Dwyer-Joyce

Prof. Rob Dwyer-Joyce replied by email and shared two scientific papers relevant to the question. His comments and publications focus on experimental measurements of oil-film thickness and friction in piston ring–liner contacts.

He also invited us to contact him again if further clarification is needed.

#### Documents received

**Paper 1 – Experimental and numerical investigations of oil film formation and friction in a piston ring–liner contact**

- Authors: Emin Y. Avan, Andrew Spencer, Rob S. Dwyer-Joyce, Andreas Almqvist and Roland Larsson.
- Journal: Proceedings of the Institution of Mechanical Engineers, Part J: Journal of Engineering Tribology, 2013, Vol. 227(2), pp. 126–140.
- DOI: https://doi.org/10.1177/1350650112464706

**Paper 2 – An experimental and numerical investigation of frictional losses and film thickness for four cylinder liner variants for a heavy duty diesel engine**

- Authors: Andrew Spencer, Emin Yusuf Avan, Andreas Almqvist, Rob S. Dwyer-Joyce and Roland Larsson.
- Journal: Proceedings of the Institution of Mechanical Engineers, Part J: Journal of Engineering Tribology, 2013, Vol. 227(12), pp. 1319–1333.
- DOI: https://doi.org/10.1177/1350650113491244

### 3.2 Second response – Prof. Martin Priest

On 15 December 2026, Prof. Martin Priest contributed to the email exchange with additional technical recommendations and scientific references.

His response broadened the investigation beyond oil-film thickness and friction measurements. It covered several experimental techniques, engine test methods, bench testing and research on wear modelling.

Main contributions:

- Explained that oil-film thickness can be measured using ultrasound, optical windows, capacitance sensors and laser-induced fluorescence.
- Described the use of strain gauges and a grasshopper linkage to measure piston friction in an engine.
- Recommended research on piston-ring wear modelling and experimental wear mechanisms.
- Identified the Phoenix TE77 as a widely used reciprocating bench test rig for studying piston ring–liner friction and wear-related behaviour.
- Offered to share a PhD thesis containing oil-film thickness measurements from several engines.

## 4. Analysis of the shared research and recommendations

### 4.1 Independent measurements

The two papers shared by Rob Dwyer-Joyce demonstrate the use of two complementary experimental measurements:

| Measurement | Experimental method | Purpose |
|---|---|---|
| Friction force | Force transducer | Measures the tangential friction force between the piston ring and cylinder liner |
| Oil-film thickness | Ultrasonic sensors | Measures the lubricant film separating the two surfaces |

The first paper uses a reciprocating test rig to reproduce the ring–liner contact. Friction is measured over the cycle, while ultrasonic sensors measure the oil-film thickness.

The second paper also compares experimentally measured friction and film thickness with numerical predictions, using four different cylinder liner surface variants.

These measurements provide independent references for evaluating the friction and lubrication behaviour predicted by a model.

### 4.2 Importance of operating conditions

The experiments show that contact behaviour depends on several operating parameters:

- **Sliding speed:** influences the formation of the lubricant film.
- **Normal load:** affects the minimum film thickness and the contact between surface asperities.
- **Lubricant viscosity:** has a significant influence on film thickness and friction.
- **Temperature:** affects lubricant viscosity and therefore lubrication behaviour.
- **Surface roughness:** influences friction and the transition between lubrication regimes.

These parameters should be controlled and recorded when comparing experimental measurements with simulation results.

### 4.3 Main findings from the two papers

The papers report that:

- Experimental friction measurements correlate well with numerical predictions under the investigated test conditions.
- Ultrasonic measurements provide useful independent data for understanding lubrication and validating film-thickness predictions.
- The contact can operate in different lubrication regimes, including boundary, mixed and full-film lubrication.
- Differences between experimental and simulated film thickness can arise from uncertainties in lubricant properties, particularly viscosity, and from cavitation.
- Surface roughness can significantly influence friction.

### 4.4 Limitations identified

The experimental methods also have limitations:

- Ultrasonic film-thickness measurements are affected by cavitation and by the lubricant properties used to process the signals.
- The effective lubricant viscosity inside the contact may differ from its bulk value because of temperature and shear heating.
- Bench test rigs do not perfectly reproduce all operating conditions of a real engine.
- Contact geometry and alignment can introduce differences between experiments and numerical models.
- Finding published experimental data with sufficient engine operating conditions and geometry information may be difficult.

### 4.5 Additional measurement methods suggested by Martin Priest

Martin Priest described several other methods for measuring oil-film thickness:

| Method | Principle / relevance | Consideration |
|---|---|---|
| Ultrasound | Measures oil-film thickness through the cylinder liner | Useful without requiring direct optical access, but setting it up on a small automotive engine can be difficult |
| Optical windows | Provides optical access to the ring–liner contact | Requires suitable access and modifications to the engine or test setup |
| Capacitance sensors | Uses electrical capacitance to estimate film thickness | Requires appropriate sensor integration and calibration |
| Laser-induced fluorescence (LIF) | Optical technique used to measure oil-film thickness in a fired gasoline engine | Demonstrated in real-engine research |

For the laser-induced fluorescence method, Martin recommended:

**Notay, R.S., Priest, M. and Fox, M.F. – The Influence of Lubricant Degradation on Measured Piston Ring Film Thickness in a Fired Gasoline Reciprocating Engine**

- Journal: Tribology International, 2019, Vol. 129, pp. 112–123.
- DOI: https://doi.org/10.1016/j.triboint.2018.07.002

He also mentioned that ultrasound measurements have been more successful on large marine diesel engines, where cylinder access is easier. This is an important practical limitation for a potential small-engine validation setup.

Martin Priest also shared Jack Rooke's PhD thesis, *Ultrasonic Measurements of the Piston Ring Lubricant Film Thickness in Three Different Sized Engines* (University of Sheffield, 2021). The thesis presents ultrasonic measurements on three engines from different sectors, under motored and fired operating conditions. It provides experimental results showing how oil-film thickness varies with operating conditions such as engine speed and load. This reference could be useful for evaluating our lubrication model, provided that the available measurements and engine parameters are sufficiently detailed for comparison.

### 4.6 Friction measurement in a real engine

For measuring piston friction in an operating engine, Martin mentioned the use of:

- Strain gauges mounted on the piston.
- A grasshopper linkage to extract the measurement signals.

He recommended the following publications for further investigation:

**Mufti, R.A., Priest, M. and Chittenden, R.J. – Analysis of Piston Assembly Friction Using the Indicated Mean Effective Pressure Experimental Method to Validate Mathematical Models**

- Journal: Proceedings of the Institution of Mechanical Engineers, Part D: Journal of Automobile Engineering, 2008, Vol. 222(D8), pp. 1441–1457.

**Mufti, R.A. and Priest, M. – Technique of Simultaneous Synchronised Evaluation of the Tribological Components of an Engine under Realistic Conditions**

- Journal: Proceedings of the Institution of Mechanical Engineers, Part D: Journal of Automobile Engineering, 2009, Vol. 223(D10), pp. 1311–1325.

**Mufti, R.A. and Priest, M. – Effect of Engine Operating Conditions and Lubricant Rheology on the Distribution of Losses in an Internal Combustion Engine**

- Journal: Journal of Tribology, ASME, 2009, Vol. 131(4), pp. 041101-1–041101-9.

These publications may help identify experimental friction data and understand how engine operating conditions and lubricant properties affect friction losses.

### 4.7 Bench testing and the Phoenix TE77

Martin identified the Phoenix TE77 as a well-known reciprocating test rig used to study piston ring–liner contact.

The principle is to slide a section of piston ring against a cylinder liner sample under controlled conditions. This makes it possible to investigate friction and wear-related behaviour without requiring a complete operating engine.

Martin also referred to research using the TE77 to measure oil-film thickness and friction and compare experimental results with numerical models.

Relevant publications include:

**Smith, O., Priest, M., Taylor, R.I., Price, R., Cantlay, A. and Coy, R.C. – Simulated Fuel Dilution and Friction Modifier Effects on Piston Ring Friction**

- Journal: Proceedings of the Institution of Mechanical Engineers, Part J: Journal of Engineering Tribology, 2006, Vol. 220(J3), pp. 181–189.

**Papadopoulos, P., Priest, M. and Rainforth, W.M. – Investigation of Fundamental Wear Mechanisms at the Piston Ring and Cylinder Wall Interface in Internal Combustion Engines**

- Journal: Proceedings of the Institution of Mechanical Engineers, Part J: Journal of Engineering Tribology, 2007, Vol. 221(J3), pp. 333–343.

**De Silva, P.R., Priest, M., Lee, P.M., Coy, R.C. and Taylor, R.I. – Tribometer Investigation of the Frictional Response of Piston Rings with Lubricant Contaminated with the Gasoline Engine Biofuel Ethanol and Water**

- Journal: Proceedings of the Institution of Mechanical Engineers, Part J: Journal of Engineering Tribology, 2011, Vol. 225(6), pp. 347–358.
- DOI: https://doi.org/10.1177/2041305X10394758

**Morina, A., Lee, P.M., Priest, M. and Neville, A. – Challenges of Simulating 'Fired Engine' Ring-Liner Oil Additive/Surface Interactions in Ring-Liner Bench Tribometer**

- Journal: Tribology – Materials, Surfaces and Interfaces, 2011, Vol. 5(1), pp. 25–33.
- DOI: https://doi.org/10.1179/1751584X11Y.0000000003

These references should be examined to understand which experimental measurements can be obtained from a bench test and whether the resulting data could be used to validate our model.

### 4.8 Wear modelling and validation

Martin recommended several publications specifically relevant to wear modelling and lubricant-sensitive friction models.

**Priest, M., Dowson, D. and Taylor, C.M. – Predictive Wear Modelling of Lubricated Piston Rings in a Diesel Engine**

- Journal: Wear, 1999, Vol. 231(1), pp. 89–101.

This publication is directly relevant to understanding how piston-ring wear can be predicted in a lubricated engine.

**Roshan, R., Priest, M., Neville, A., Morina, A., Xia, X., Green, J.H., Warrens, C.P. and Payne, M.J. – Friction Modelling in an Engine Valve Train Considering the Sensitivity to Lubricant Formulation**

- Journal: Proceedings of the Institution of Mechanical Engineers, Part J: Journal of Engineering Tribology, 2009, Vol. 223(J3), pp. 413–424.

**Roshan, R., Priest, M., Neville, A., Morina, A., Xia, X., Warrens, C.P. and Payne, M.J. – A Boundary Lubrication Friction Model Sensitive to Detailed Engine Oil Formulation in an Automotive Cam/Follower Interface**

- Journal: Journal of Tribology, ASME, 2011, Vol. 133(4), pp. 042101-1–042101-9.
- DOI: https://doi.org/10.1115/1.4004880

These papers may help us understand how lubricant formulation influences friction and how wear models can be developed. However, the references still need to be studied to identify the experimental measurements and datasets used to validate wear predictions.

## 5. Implications for V-Twin

The expert feedback supports using friction force and oil-film thickness as complementary reference measurements for validating the lubrication and friction behaviour of the piston ring–liner model.

It also highlights several possible experimental approaches for obtaining reference data, from controlled bench testing to measurements in real engines.

| V-Twin aspect | Implication |
|---|---|
| Friction model | Compare predicted friction force with independent experimental measurements |
| Lubrication model | Compare predicted minimum oil-film thickness with experimental measurements, where available |
| Operating conditions | Record and control speed, load, lubricant viscosity and temperature |
| Model assumptions | Consider surface roughness, lubrication regimes and cavitation |
| Two-oil comparison | Keep operating conditions consistent when comparing the behaviour of two lubricants |
| Wear model | Investigate independent wear measurements and reference datasets before claiming wear-model validation |
| Reference data | Assess whether published experimental datasets, including the measurements presented in Rooke's thesis, provide sufficient operating-condition and geometry information for comparison with our model. |

**Important distinction:** friction force and oil-film thickness measurements can help validate the lubrication and friction parts of the model. They do not, on their own, directly validate the predicted wear rate. A separate wear measurement or reference dataset is needed for that purpose.

The TE77 bench-test approach and the publications on piston-ring wear mechanisms are potential starting points for investigating this additional validation requirement.

## 6. Proposed actions and decisions

| Item | Proposed action | Status |
|---|---|---|
| Friction validation | Identify how friction force could be used as an independent reference for the model | To be assessed |
| Film-thickness validation | Investigate whether published ultrasonic or other film-thickness data could be used as a reference dataset | To be assessed |
| Operating conditions | Define the conditions that must be controlled and recorded during validation | To be defined |
| Two-oil comparison | Check whether both oils can be compared under identical operating conditions | To be defined |
| Bench testing | Investigate the TE77 approach and the experimental data available from published studies | To be investigated |
| Wear validation | Study the recommended wear-modelling and wear-mechanism publications to identify independent wear measurements | To be investigated |
| Reference datasets | Assess whether the recommended publications provide sufficient data and geometry information for our model | To be investigated |
| PhD thesis | Review Jack Rooke's thesis and identify experimental results suitable for comparison with our model | Received – initial review completed |
| Dataset suitability | Identify the numerical measurements, operating conditions, engine geometry and lubricant properties available in the thesis | To be assessed |

No implementation or model change is considered completed at this stage. The team must review these recommendations and agree on the resulting technical decisions.

## 7. Follow-up

### Rob Dwyer-Joyce

Rob invited the team to contact him again if further clarification is needed.

Possible follow-up questions:

- Which experimental setup would be the most realistic and accessible for our validation objectives?
- What additional measurement would you recommend to validate actual wear predictions?
- What should we consider when comparing two oils with different viscosity characteristics?

### Martin Priest

Martin shared a PhD thesis by Jack Rooke on ultrasonic measurements of piston-ring lubricant film thickness in three different sized engines.

The thesis has been received and is being reviewed to assess whether its experimental results can provide useful reference data for V-Twin.

Further investigation is needed to determine whether the available measurements and operating conditions are sufficiently detailed for direct comparison with our model.