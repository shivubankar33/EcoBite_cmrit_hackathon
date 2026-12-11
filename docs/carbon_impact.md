# Carbon impact estimates

EcoBite records a CO₂e estimate only after a producer verifies a pickup. Confirmed
reservations are not counted as rescued food. A unique record per reservation prevents
duplicate calculations.

## Calculation

`rescued food mass (kg) × selected food factor (kg CO₂e/kg food)`

Mass units are normalized from kg, g, lb, oz, or metric tonnes. For a count or
volume unit such as a box, pack, portion, tray, item, or litre, the producer must
provide a measured average net food weight in kg per listing unit. If weight or a
matching food factor is missing, EcoBite records the completed pickup but does not
report a CO₂e estimate.

The producer selects the closest documented food type for the listing. For mixed
meals this is only a proxy for the selected food type; EcoBite does not infer a
recipe or ingredient mix.

## Source and limitations

Food factors are the food-product greenhouse-gas intensities from Poore and
Nemecek (2018), served in the Our World in Data chart
[Greenhouse gas emissions per kilogram](https://ourworldindata.org/grapher/ghg-per-kg-poore).
The chart data are 2010 global lifecycle averages and include land-use change,
on-farm emissions, inputs, processing, transport, packaging, and retail. Each
factor is stored with its source and version on the calculation record.

The estimate assumes a rescued kilogram displaces production of a like-for-like
replacement. It is an estimate, not a directly measured reduction, and does not
include avoided waste-treatment emissions. Factors are global averages and may
not represent local producers or specific recipes.

Development dashboards label their figures as sample data. Historical impact
records without a factor version are treated as legacy/unverified and excluded
from current impact totals.
