# Camera moves for real rooms

Every move here stays inside what one photo shows. The camera is a steady gimbal at eye level (about 1.5 m) unless the move says otherwise: no handheld shake, no fast zooms, no rolls. One move per clip, slow enough that a viewer can read the room. The "move sentence" goes into the shot prompt template in `SKILL.md`.

## The moves

| Move | Move sentence | Best for | Length | Keep it honest |
|---|---|---|---|---|
| Slow dolly in | "The camera glides slowly straight forward into the room" | Rooms with depth: living, open-plan, hallways | 5 to 6 s | Stop well before the far wall; never pass through a doorway |
| Push-in | "The camera pushes in slowly toward the {feature}" | A hero feature: kitchen island, fireplace, freestanding tub, the view | 4 to 5 s | The feature must already be large in the photo |
| Pull-back reveal | "The camera starts close on the {detail} and pulls back slowly to show the whole room" | Opening a room from a detail: a tap, a light fitting, a textured wall | 5 to 6 s | Start frame is the photo itself; the pull-back only goes as wide as the photo |
| Lateral slide (parallax) | "The camera slides slowly sideways to the {left/right}, the {foreground piece} passing in front of the room behind it" | Rooms with a clear foreground: a sofa, a counter, a bed end, a plant | 5 to 6 s | Short travel, about a metre; the far wall stays put |
| Pedestal rise | "The camera rises slowly from counter height to eye level" | Kitchens, bathroom vanities, dining tables | 4 to 5 s | Starts low only when the photo was shot low |
| Gentle arc | "The camera arcs slowly a few degrees to the {left/right} around the {island/table/bed}" | A centrepiece with space around it | 5 s | At most about 15 degrees; a wider arc invents the unseen side |
| Tilt up | "The camera tilts slowly up from the {floor/door} to the {ceiling/beams/skylight}" | Double-height spaces, stairs, facades, feature ceilings | 4 to 5 s | Only to what the photo shows at the top |
| Slow pan | "The camera pans slowly to the {left/right} across the room" | Wide photos of long rooms or views | 5 s | Pan only within the frame width; never past the photo's edge |
| Locked-off | "The camera holds still; only the {curtains/water/trees outside} move gently" | Views, pools, a calm closing shot | 4 to 6 s | The moving element must be in the photo |
| Exterior approach | "The camera moves slowly toward the front door along the path" | Arrival shot from the street or garden | 5 to 6 s | Stops before the door; the facade and garden stay as photographed |
| Exterior rise | "The camera rises slowly a few metres, revealing more of the roofline and garden" | A hero exterior with sky above | 5 to 6 s | A few metres, not a flyover; say no drone footage was captured |

## Choosing per room

| Room | First choice | Second choice |
|---|---|---|
| Exterior, arrival | Exterior approach | Exterior rise |
| Entry, hallway | Slow dolly in | Tilt up (stairs) |
| Living room | Lateral slide | Slow dolly in |
| Kitchen | Push-in to the island | Pedestal rise |
| Dining | Gentle arc around the table | Lateral slide |
| Main bedroom | Slow dolly in toward the bed | Lateral slide past the bed end |
| Other bedrooms | Lateral slide | Slow pan |
| Bathroom | Push-in to the tub or vanity | Pedestal rise |
| Balcony, terrace, view | Locked-off with moving clouds or trees | Push-in toward the view |
| Pool, garden | Lateral slide along the edge | Locked-off |
| Closing shot | Exterior pull-back or the best view, locked-off | Exterior rise |

## Rhythm

- Alternate direction between neighbouring shots: left, in, right, rise. Two slides the same way in a row read as one long shot that jumps.
- Cut on movement: end a slide while it still moves, start the next shot already moving.
- Hold the hero rooms longer (6 s) and the small rooms shorter (4 s).
- Open and close on the exterior or the best view; never close on a bathroom.

## Words that cause trouble

- "Walk through", "enter the next room", "turn around", "360", "orbit the room", "fly through": all make the model invent unseen space.
- "Cinematic", "dramatic", "epic" alone: the model adds speed and lens flares. Name the move instead.
- "Zoom": reads as a lens zoom with distortion. Say "pushes in".
- Any person, pet or car in the prompt.
- A car or person already in the photo, with a move that ends on the photo's framing (`last_frame_url`, or "ending on the composition of"): the model must bring it to the spot the photo shows and may drive the car backwards to get there. Write "the cars stay parked, people stay where they are", or open the shot on the photo instead. Check a strip of frames: anything moving moves the way it faces.
