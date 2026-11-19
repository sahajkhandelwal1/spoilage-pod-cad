# Bill of materials

Concept model. Dimensions are approximate and taken from typical real parts.

105 part types, 174 placed parts. 57 core, 34 extended, 14 frontier.

## Mid-frame

| ID | Part | Tier | Qty | Size (mm) | Reference part | Purpose |
|---|---|---|---|---|---|---|
| M.3 | Hex standoffs | CORE | 12 | M2, 4 mm across flats |  | Brass spacers that stack the decks on the four screw columns |
| M.1 | Mid-frame chassis | CORE | 1 | DIA 97 x 10.8 |  | Glass-filled nylon skeleton: battery tray, board posts and the four screw pillars |
| M.2 | Brass heat-set inserts | CORE | 4 | M2, DIA 3.2 x 4 |  | Metal threads so the shell can be opened many times |

## L0 Base

| ID | Part | Tier | Qty | Size (mm) | Reference part | Purpose |
|---|---|---|---|---|---|---|
| 0.1 | Base shell | CORE | 1 | DIA 104 x 24, 2.0 wall |  | Lower housing; sealed, washable, food-contact-safe polypropylene |
| 0.5 | Silicone feet | CORE | 4 | DIA 8 x 1.6 |  | Non-slip feet that also hide the four shell screws |
| 0.6 | Pressure-equalising vent | CORE | 1 | DIA 6 x 0.8 | Gore PolyVent class | ePTFE vent: lets pressure equalise without letting water in |
| 0.2 | Wireless charging coil | CORE | 2 | DIA 40 x 1.0 on DIA 44 x 0.5 ferrite | Qi receiver coil on ferrite | Sealed charging with no open port, so the pod can be washed |
| 0.3 | Mounting magnets | CORE | 3 | DIA 10 x 2, x3 |  | Hold the pod to a fridge wall or a steel bin |
| 0.4 | NFC antenna | EXTENDED | 1 | 30 x 30 x 0.2 flex loop |  | Tap a phone to pair the pod or log a new food item |

## L5 Interface

| ID | Part | Tier | Qty | Size (mm) | Reference part | Purpose |
|---|---|---|---|---|---|---|
| 5.10 | Shell screws | CORE | 4 | M2 x 8 |  | M2 x 8 stainless Torx screws into brass inserts |
| 5.1 | Top shell | CORE | 1 | DIA 104 x 45, 2.0 wall |  | Upper housing with ribs, sensor window and dye-card slot |
| 5.2 | Side intake ring | CORE | 1 | DIA 104 x 7, 48 slots 1.2 x 3 |  | 48-slot band: air intake from every direction |
| 5.3 | Exhaust port louvre | CORE | 1 | DIA 4 port |  | Sample air leaves here, on the far side from the intake valve |
| 5.8 | Gasket | CORE | 2 | DIA 102, 1.6 section |  | Seals the shell seams against moisture |
| 5.9 | Dye card slot door | EXTENDED | 1 | 26 x 4 x 2 |  | Swap the dye card without opening the pod |
| 5.11 | Top window | CORE | 1 | DIA 78 x 2 |  | Smoke-grey window over the display |
| 5.12 | Front sensor window | EXTENDED | 1 | 35 x 9.4 x 1 |  | IR-transparent window for the outward-looking sensors |
| 5.4 | E-paper display | CORE | 1 | 31.8 x 37.3 x 1.0, active 27.5 x 27.5 | 1.54 inch e-paper module | Shows the answer without a phone and uses almost no power |
| 5.5 | RGB light ring | CORE | 2 | DIA 80 ring, 12 LEDs, frosted diffuser |  | Green, amber or red at a glance |
| 5.6 | Capacitive touch button | CORE | 1 | DIA 14 x 0.2 copper pad |  | Tap to wake, or to tell the pod a new food was added |
| 5.7 | Piezo buzzer | CORE | 1 | DIA 9 x 1.8 brass disc |  | Sounds the use-today alert |
| 5.13 | Interface flex | CORE | 1 | 10 wide x 0.2 thick |  | Ribbon that carries the display, light ring and touch signals down to Layer 2 |

## L1 Power

| ID | Part | Tier | Qty | Size (mm) | Reference part | Purpose |
|---|---|---|---|---|---|---|
| 1.1 | Lithium polymer battery | CORE | 1 | 50 x 34 x 6 | 1200 mAh 3.7 V pouch cell with protection board | Weeks of runtime between charges |
| 1.2 | Power board | CORE | 1 | DIA 78 x 1.6 crescent |  | Carries charging, power rails and battery monitoring |
| 1.3 | Wireless power receiver IC | CORE | 1 | 4 x 4 x 0.8 | Qi receiver, STWLC38 class | Turns coil energy into charge current |
| 1.4 | Battery charger and power management IC | CORE | 1 | 3 x 3 x 0.8 | nPM1300 class PMIC | Safe charging and the 3.3 V / 1.8 V rails |
| 1.5 | Fuel gauge IC | CORE | 1 | 2 x 2 x 0.6 | MAX17048 class | Accurate battery percentage in the cold |
| 1.6 | Battery temperature thermistor | CORE | 1 | 1.6 x 0.8 x 0.8 | 10k NTC bead | Stops charging if the cell is too cold |
| 1.7 | Supercapacitor | EXTENDED | 1 | DIA 8 x 12 | 0.47 F radial cell | Supplies short bursts for the pump and sensor heaters |
| 1.8 | Board-to-board connectors | CORE | 2 | 12 x 3 x 5.8 mated | 0.8 mm pitch mezzanine pair | Join the power board to the main board |
| 1.9 | Battery connector | CORE | 1 | 5 x 4.5 x 3.5 | JST-PH 2-pin | Lets the cell be replaced without soldering |
| 1.10 | Power inductors and passives | CORE | 2 |  |  | Switching regulator inductors, decoupling and sense parts |

## L2 Logic

| ID | Part | Tier | Qty | Size (mm) | Reference part | Purpose |
|---|---|---|---|---|---|---|
| 2.1 | Main board | CORE | 1 | DIA 90 x 1.6, matte black |  | The brain: six-layer board carrying compute, radios and memory |
| 2.2 | Main microcontroller with wireless | CORE | 1 | 15.4 x 20.5 x 2.4 | Espressif ESP32-S3-MINI-1 | Runs the pod; Wi-Fi and Bluetooth to the phone and cloud |
| 2.3 | Neural processing chip (edge AI accelerator) | EXTENDED | 1 | 10 x 10 x 1.2 BGA | STM32N6 class MCU with neural accelerator | On-device AI: spoilage classifier and shelf-life forecast, so no data has to leave the home for a reading |
| 2.4 | Low-power sensor hub microcontroller | EXTENDED | 1 | 6 x 6 x 0.9 | Nordic nRF52 / Ambiq Apollo class | Keeps sampling while the main chip sleeps; the on-pod learning agent picks the next sensor settings here |
| 2.5 | Flash memory | CORE | 1 | 8 x 6 x 0.8 | SOIC-8 NOR flash | Stores weeks of readings if Wi-Fi is down |
| 2.6 | Model memory (second flash) | EXTENDED | 1 | 6 x 5 x 0.8 |  | Holds the per-food models downloaded from the cloud |
| 2.7 | Secure element | EXTENDED | 1 | 3 x 2 x 0.6 | Microchip ATECC608 | Device identity and encrypted uploads |
| 2.8 | Real-time clock crystal | CORE | 1 | 3.2 x 1.5 x 0.9 | 32.768 kHz | Timestamps every reading |
| 2.9 | Thread / Matter radio and chip antenna | EXTENDED | 2 | 5 x 5 x 0.9; antenna 8 x 3 x 1.3 | 802.15.4 radio + ceramic antenna | Talks to smart fridges and home hubs |
| 2.10 | Accelerometer | CORE | 1 | 2 x 2 x 1 | ST LIS2DH12 | Detects the drawer or door opening, and pod orientation |
| 2.11 | Ambient light sensor and light pipe | CORE | 2 | 2 x 2 x 0.8 |  | Fridge light on means the door is open; logs door-open time |
| 2.12 | Barometric pressure sensor | EXTENDED | 1 | 2 x 2 x 0.75 | Bosch BMP390 | Corrects gas readings for pressure |
| 2.13 | Debug header | CORE | 1 | 6.5 x 3.5 x 4 | 1.27 mm pitch 2 x 5 | Programming and test |
| 2.14 | Passive components | CORE | 3 | about 60 x 0402, 6 inductors |  | Decoupling capacitors, resistors and regulator inductors |
| 2.15 | Copper heat spreader | EXTENDED | 1 | 12 x 12 x 0.5 |  | Spreads heat from the neural chip into the board |
| 2.16 | Sub-GHz LoRa radio and antenna | FRONTIER | 3 | 4 x 4 x 0.9 | Semtech SX1262 + flex antenna | Reaches the router from inside a metal fridge, where 2.4 GHz struggles |
| 2.17 | MEMS microphone | FRONTIER | 1 | 3.5 x 2.65 x 1 | Knowles SPH0645 class | Hears the compressor cycle to learn the fridge's cooling pattern |
| 2.18 | RF shield can | CORE | 1 | 14 x 30 x 2 |  | Keeps the radios from disturbing the sensor front ends |
| 2.19 | Flex cable connectors | CORE | 5 | 12 x 3 x 1.2 | 0.5 mm pitch FPC | Sockets for the ribbons that run up to the upper decks |

## L3A Pneumatics

| ID | Part | Tier | Qty | Size (mm) | Reference part | Purpose |
|---|---|---|---|---|---|---|
| 3.1 | Chamber manifold | CORE | 1 | DIA 91 x 6, clear |  | Sealed 3 mm air channels so every sensor sees the same air sample |
| 3.2 | Intake membrane | CORE | 3 | DIA 12 x 0.3 | ePTFE disc in a mint holder | ePTFE: water-repellent but lets gas through; keeps liquid and condensation out |
| 3.3 | Dust mesh | CORE | 1 | DIA 11 x 0.2 | stainless mesh | Keeps particles off the sensors |
| 3.4 | Selector valve (3-way micro solenoid) | EXTENDED | 1 | DIA 7 x 28, three barbed ports |  | Switches between food air and clean reference air |
| 3.5 | Zero-air scrubber cartridge | EXTENDED | 1 | DIA 14 x 22 |  | Activated carbon makes clean reference air so the pod can re-zero itself and cancel sensor drift |
| 3.6 | Preconcentrator | EXTENDED | 1 | DIA 6 x 25 glass tube, gold heater coil |  | Traps faint gases over minutes, then releases them as one stronger pulse so early spoilage shows sooner |
| 3.7 | Piezo micro blower | CORE | 1 | 20 x 20 x 1.85 | Murata MZB1001T02 | Silent pump that draws the air sample through |
| 3.23 | Manifold fittings and silicone tubing | CORE | 1 | 2.6 mm tube |  | Barbed ports and tubing that link the deck together |
| 3.24 | Scrub valve | FRONTIER | 1 | DIA 6 x 18 |  | Sends exhaust air through the ethylene absorber when fruit is ripening too fast |
| 3.25 | Ethylene absorber cartridge | FRONTIER | 1 | DIA 12 x 20 |  | Permanganate beads strip the ripening gas from the drawer: a physical actuator for the closed loop |
| 3.26 | Nafion dryer coil | FRONTIER | 1 | DIA 13.5 x 11 coil | Perma Pure Nafion tubing | Strips water vapour that would confuse the metal-oxide sensors |
| 3.27 | Peltier cold trap and heatsink | FRONTIER | 1 | 8 x 8 x 2.5; sink 10 x 6 x 10 | 8 x 8 mm thermoelectric cooler | Chills the preconcentrator to catch more volatiles before the heater flashes them off |
| 3.28 | Micro gas-chromatography column | FRONTIER | 1 | 20 x 20 x 1 | MEMS silicon-glass GC column | Etched serpentine separates gases in time, so overlapping smells can be told apart |
| 3.29 | FAIMS ion-mobility chip | FRONTIER | 1 | 12 x 12 x 2 | Owlstone class FAIMS | Separates gas ions by mobility: a second chemical-separation axis |
| 3.30 | Mass flow sensor | FRONTIER | 1 | 5 x 8 x 5 | Sensirion SDP3x class | Measures the exact air volume of each sample |
| 3.31 | Pneumatics driver board | EXTENDED | 1 | 20 x 7 x 1 |  | Drives the valves, heater, cooler and blower |
| 3.32 | Condensation comb electrode | FRONTIER | 1 | 8 x 8 x 0.2 |  | Detects moisture in the intake before it reaches the membrane |

## L3B Gas sensing

| ID | Part | Tier | Qty | Size (mm) | Reference part | Purpose |
|---|---|---|---|---|---|---|
| 3.8 | Gas sensor daughterboard | CORE | 1 | DIA 91 x 1.0, white solder mask |  | Floor of the sensing chamber; carries every gas sensor |
| 3.9 | Metal-oxide gas sensor array | CORE | 8 | 3 x 3 x 0.93 each, 2 x 4 grid at 6 pitch | Bosch BME688 | Eight sensors run at different heater temperatures; the pattern across them is the smell fingerprint |
| 3.10 | VOC and NOx index sensor | CORE | 1 | 2.4 x 2.4 x 0.85 | Sensirion SGP41 | Second opinion on total volatile gases |
| 3.11 | Ammonia sensor (electrochemical) | CORE | 1 | 20 x 20 x 3.8 | SPEC Sensors 110-series | Ammonia is the main marker of meat and fish spoilage |
| 3.12 | Hydrogen sulfide sensor (electrochemical) | CORE | 1 | 20 x 20 x 3.8 | SPEC Sensors 110-series | Sulfur gases from poultry, eggs and dairy |
| 3.13 | Ethylene sensor (electrochemical) | EXTENDED | 1 | DIA 20 x 17 |  | Ethylene is the ripening hormone for fruit and vegetables |
| 3.14 | Ethanol sensor | EXTENDED | 1 | 20 x 20 x 3.8 |  | Fermentation in fruit, juice and bread |
| 3.15 | Carbon dioxide sensor (photoacoustic) | CORE | 1 | 10.1 x 10.1 x 6.5 | Sensirion SCD41 | CO2 rises as microbes and produce respire |
| 3.16 | Oxygen sensor (optical luminescence) | EXTENDED | 1 | DIA 10 x 12 |  | Oxygen falls in a sealed bin as food respires |
| 3.17 | Photoionisation detector | EXTENDED | 1 | DIA 20 x 16.6 | ION Science MiniPID 2 | Parts-per-billion reading of total organic vapours: the lab-grade sensor in the pod |
| 3.18 | Quartz crystal microbalance array | EXTENDED | 4 | DIA 8 x 0.3 discs, x4 |  | Each coated crystal changes frequency as specific gases stick to it: four more fingerprint channels |
| 3.19 | Trimethylamine-tuned sensor | EXTENDED | 1 | DIA 9 x 8 | TO-39 metal-oxide can | Trimethylamine is the fishy smell of seafood spoilage |
| 3.20 | Temperature and humidity sensor | CORE | 1 | 1.5 x 1.5 x 0.5 | Sensirion SHT45 | Corrects every gas reading; drives the shelf-life forecast |
| 3.21 | Chamber micro-heater | EXTENDED | 1 | 15 x 15 x 0.3 polyimide film |  | Holds the chamber just above dew point to stop condensation |
| 3.22 | Flex cable to main board | CORE | 1 | 10 wide x 0.2 thick |  | Carries all sensor signals down to Layer 2 |
| 3.33 | Sensing chamber wall and seal | CORE | 2 | DIA 80 x 18.4 |  | Clear wall and gasket that enclose the air sample over the sensors |
| 3.34 | Chamber lid with card rails | CORE | 1 | DIA 80 x 1.2 |  | Clear lid the optics look through; rails hold the dye card |
| 3.35 | Electrochemical front-end ICs | CORE | 4 | 4 x 4 x 0.8, x4 | TI LMP91000 class | Potentiostats that bias each electrochemical cell and read its current |
| 3.36 | Precision ADC and sensor passives | CORE | 2 | 4 x 4 x 0.8 |  | 24-bit converter, references and filtering for the sensor signals |

## L4 Optical

| ID | Part | Tier | Qty | Size (mm) | Reference part | Purpose |
|---|---|---|---|---|---|---|
| 4.2 | Colour-changing dye array card (replaceable) | EXTENDED | 1 | 22 x 22 x 0.8 array, 6 x 6 dots, on a slide-out carrier |  | Chemical dyes that change colour with specific gases: an independent method that cross-checks the electronics |
| 4.5 | Colour reference patch | EXTENDED | 1 | 6 x 22 x 0.3 |  | Lets the camera correct for its own drift |
| 4.10 | UV-C sanitising LED | EXTENDED | 1 | 3.5 x 3.5 x 1.2 |  | Cleans the sensing chamber between foods so one item does not contaminate the next reading |
| 4.1 | Optical deck plate | CORE | 1 | DIA 91 x 1.6, centre window DIA 24 |  | Matte black board that carries the optics above the sensing chamber |
| 4.3 | Micro camera | EXTENDED | 1 | 8 x 8 x 6 | OV2640 module | Photographs the dye card to read its colours |
| 4.4 | White LED ring | EXTENDED | 6 | 2 x 1.25 x 0.7, x6 at radius 10 |  | Fixed lighting so colour readings are repeatable |
| 4.6 | Multispectral light sensor | EXTENDED | 1 | 3.1 x 2.0 x 1.0 | ams AS7341 (11 channels) | Reads colour in narrow bands the camera cannot separate |
| 4.7 | Near-infrared emitters | EXTENDED | 2 | 3 x 3 x 1.5, x2 |  | Near-infrared light for the spectral sensor |
| 4.8 | Thermal camera array | EXTENDED | 1 | DIA 9 x 8 | Melexis MLX90640 (32 x 24 pixels) | Maps the temperature of the food and finds warm spots in the drawer |
| 4.9 | Time-of-flight distance sensor | EXTENDED | 1 | 4.4 x 2.4 x 1.0 | ST VL53L4CD | Estimates how full the drawer or bin is |
| 4.11 | Mini spectrometer | FRONTIER | 1 | 11.5 x 4 x 3.1 | Hamamatsu C14384MA class | Full spectrum of the dye card, far finer than a colour camera |
| 4.12 | Outward camera | FRONTIER | 1 | 8 x 8 x 6 | OV2640 module | Looks at the food itself for visible mould and browning |
| 4.13 | 60 GHz radar | FRONTIER | 1 | 6.5 x 5 x 0.9 | Infineon BGT60TR13C (antenna in package) | Senses drawer contents and motion in the dark, through packaging |
| 4.14 | UV-A fluorescence LEDs | FRONTIER | 2 | 1.6 x 1.6 x 0.7, x2 |  | 365 nm light makes spoilage by-products fluoresce for the camera |
| 4.15 | Camera ring board | EXTENDED | 1 | DIA 28 x 0.8 |  | Small board that holds the camera, LED ring and spectral sensor on axis |
| 4.16 | Front sensor bar | EXTENDED | 1 | 34 x 9.4 x 1 |  | Vertical board that points the outward sensors through the side window |
| 4.17 | Optical flex and image processor | EXTENDED | 6 | 4 x 4 x 0.8 |  | Image signal processor, LED driver and the ribbon to Layer 2 |
| 4.18 | Deck screws | CORE | 4 | M2 x 4 |  | M2 screws that clamp the deck stack to the standoffs |
