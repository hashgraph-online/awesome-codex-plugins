# Grid of points

## Coordinates

Start from the pin of the business: latitude `lat0`, longitude `lng0`, in degrees. For a spacing
of `d` kilometres:

- one step north or south: `d / 111.32` degrees of latitude;
- one step east or west: `d / (111.32 * cos(lat0))` degrees of longitude (cos of the latitude in
  degrees).

For a 3 by 3 grid the steps are -1, 0 and 1 in each direction; for 5 by 5, -2 to 2. Round to 5
decimal places (about 1 metre).

Example: pin at 50.06143, 19.93658 (Kraków), spacing 1 km. Latitude step 1 / 111.32 = 0.00898.
cos(50.06143) = 0.6420, so longitude step 1 / (111.32 * 0.6420) = 0.01399.

| | west | centre | east |
|---|---|---|---|
| north | 50.07041, 19.92259 | 50.07041, 19.93658 | 50.07041, 19.95057 |
| centre | 50.06143, 19.92259 | 50.06143, 19.93658 * | 50.06143, 19.95057 |
| south | 50.05245, 19.92259 | 50.05245, 19.93658 | 50.05245, 19.95057 |

Do the arithmetic carefully and show the table to the user before the searches. Points in a river,
a forest or outside the service area can be skipped; mark them `skipped`.

## Zoom

Keep the zoom the same for every point: 15 for a spacing up to 1 km, 13 to 14 for 2 to 5 km. A
lower zoom shows a wider area and shifts the results towards prominent businesses.

## Writing the grid

One table per phrase, positions only, north at the top:

| | W | C | E |
|---|---|---|---|
| N | 4 | 2 | 7 |
| C | 3 | 1 * | 5 |
| S | 9 | 6 | 20+ |

Below it: top 3 share (for example 3 of 9), average position, and the top 3 businesses at each
point in a separate list.

## Without a browser

Give the user the table of points with a ready link for each one
(`https://www.google.com/maps/search/<phrase>/@<lat>,<lng>,15z`) and ask them to open each link and
write the position next to it. Then read the grid as in the skill. Say that the positions came from
the user.
