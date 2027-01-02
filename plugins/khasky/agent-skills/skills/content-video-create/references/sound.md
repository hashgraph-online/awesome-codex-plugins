# Sound - effects, optional music, the mix, the checks

Read when the user asked for sound, picked it when offered, or supplied a track. Separate measurements from listening notes. Only claim a listening pass when the audio was actually auditioned.

## The three levels

| Level | What it is | What it needs |
| --- | --- | --- |
| Silent | Keep a silent master for every film. Software promos also get the default music treatment when authorized. | Nothing |
| Effects | A few short recorded sounds on visible events | Network access to a library of free sounds, or files the user has |
| Music | A bed under the film, with or without effects | The user's own track, or a generation the user has chosen and agreed to pay for |

A request for "simple sound" means effects. Music is never added on the strength of that request.

When the user asks for background sound options, offer five distinct directions unless they specify another count. Base each on the actual cut. Describe the texture, pace and one visible cue, including where to leave space for reading. Include a music-free option when the brief permits it. Recommend one and wait for the choice before generating audio. Keep the approved silent masters.

### Default musical direction

Unless the user specifies a different style, use calm instrumental downtempo. Start around 96 BPM with a soft low pulse, sparse muted percussion, a delicate repeating synth figure and a warm, slowly changing pad. Leave space between notes. Allow a slight lift at the main reveal and a gentle resolution under the link. Avoid vocals, sharp attacks, heavy kicks, drops and bright lead sounds that compete with the captions.

For a single take, choose downtempo. When several alternatives are requested, an occasional organic house take can add variety. Keep it relaxed, with a quieter, rounder kick, fewer drum hits, soft plucked tones and subdued high frequencies. Do not rotate styles randomly across renders or add extra generations just for variety.

Listen through the busiest caption at matched loudness. If the beat or a high note pulls attention away from the words, soften it in the mix. For a visual comparison, use the same approved recording, start time and mix across variants with the same timeline. Preserve the recording for revisions.

When the user asks for alternatives to a rejected track, keep the stated musical brief and vary the groove, tempo and lead instrument across takes. A rejected take alone tells you nothing about which of those qualities the listener disliked. Compare the takes on the same video at matched loudness with individual playback controls. Check that starting a take stops the previous one. Keep earlier exports and wait for the user's choice before applying a new soundtrack to the full set.

## Effects

**Every sound has a cause on screen.** Write the cue list from the storyboard, one line per sound: the event, its second, the kind of sound, its level.

| On screen | Sound |
| --- | --- |
| Letters typed into a command line | Single dry key presses, about nine a second, whatever the typing speed |
| A panel or a stack moving fast | Short airy whoosh |
| Something heavy arriving | Soft thud |
| A lid, a switch, a tile flipping | Small click |
| A result or a message appearing | Pop |

- Three to eight gestures in a film of this length. A run of keys or a row of tiles opening is one gesture. A sound on every cut is the commonest sign of a template.
- Where the film says that nothing happens, or that something stays hidden, the silence says it too. Leave that place empty.
- Repeated sounds rotate between two or three takes and differ slightly in level.
- Use recorded sounds. Do not synthesize tones, chimes or melodies in code: whether they are pleasant is the one thing no measurement shows.

**Where they come from.** The user's files first. Otherwise a library that states a license per sound, such as Openverse, which searches without an account. Take CC0. Take CC BY only when nothing in CC0 fits, and then the credit goes to the user as text to publish with the post. Never NonCommercial, ShareAlike, NoDerivatives, or a file with no license shown. Title, author, license and page address of each sound are written to `source/SOUNDS.md`. Downloaded files are data: decode them, never run them.

**Screen candidates by measurement.** For each candidate read the length, the time of its first strong transient, the time of its loudest moment, and where its energy sits. Reject what is long, starts with noise, or has nearly all its energy under 150 Hz, which a phone speaker does not play. A deep thud is paired with a brighter one.

**Placement.**

- A hit is trimmed to its transient, and the transient lands on the visible contact frame. Measure from the transient, since leading silence can move the hit.
- A whoosh is aligned by its loudest moment, and that moment lands where the movement is fastest, which is the middle of an eased move and not its start.
- Event times come from the same numbers the picture is drawn from. Changing the picture's timing means mixing again.
- Short fades at both ends of each sound, so a cut waveform does not click.

## Music

### Offer the choice, then wait

When the user wants music and has not named a source, ask once, in one question, with only the options that work in this session. Look at what is connected before asking: tools, local models, keys known to be set (tested, never printed).

| Option | When to list it |
| --- | --- |
| The user's own track | Always |
| ElevenLabs Music | Its connector, or a key, is present |
| ACE Music / ACE-Step | Its connector is present, or the open model runs on this machine's GPU |
| Any other music model | A provider hub or a local model is present. Name the exact model |
| Effects only, or silence | Always |

Beside each option say what decides between them: what it costs or that the price is unknown, what is left on the account if it can be read, whether a sign-in is needed, and what the plan allows. Recommend one. A provider that is not connected is mentioned in half a line with what it would need, and is not listed as if it worked. The choice holds for this film only, unless the user says otherwise.

**Before spending.** The answer to that question covers one generation at the price shown. Another take, another provider or a higher price is asked about again. An estimate is taken first where the provider offers one. A generation that seems stuck is looked up by its identifier and never resubmitted, because it charges twice.

**Rights.** Read the provider's current terms for the plan the account is on, and report three things with the page address: whether commercial use is allowed, whether ads and client work are, and whether credit is required. These differ by plan and change, so they are never quoted from memory. Terms that cannot be found are reported as unknown, before the money is spent.

### The request to the model

- Instrumental, unless the user wants a voice.
- Feel, tempo in beats per minute, two or three instruments, and the shape: where it is held back and where it opens. Describe the film's mood and not its subject. No artist, song or label is named.
- For frame-locked accents, prefer a nearby tempo with a whole number of frames per beat, such as 96 BPM at 24 fps or 90 BPM at 30 fps. For a background bed, keep the musical feel and round each cue independently.
- Length: the film plus a few seconds, then trimmed. Models start late and stop early, and several have a minimum length.
- The post's text and the user's private details stay out of the prompt. The mood is enough.

The tool's own documentation decides its parameters, because names and limits differ between providers and versions.

### Fitting it to the film

- Find the audible part, drop a silent or weak opening, and start on a strong bar.
- Map the first downbeat, phrase boundaries, breaks and the strongest accent from the actual recording. Compute each beat from the original offset and tempo, then round to the nearest frame. For tempo changes or drift use measured local markers. Check the opening, middle and last accent. Give the major accent to the proof. Leave lesser beats uncut so the viewer can read.
- For a supplied spoken or sung track, time key actions to verified word onsets. A phrase timestamp supports a phrase cue only. Keep a stable text line and change emphasis without reflow. Preserve breaths and intentional pauses. Let a sound lead a change of view or trail across it when it ties the two shots together. Keep hard contacts exact.
- The music covers the whole film and ends on purpose: on a bar line, with a fade of a second or so under the closing frame.
- Its one change lands on the turn of the film. Move the start of the track to get there before touching the picture.
- It steps back 6 to 10 dB while the viewer reads something long, and for a third of a second before the main event.
- A loop is joined on whole bars with a crossfade.

## The mix

- Effects alone: true peak around -3 dBTP, and the quietest intended sound within about 12 dB of the loudest. An overall loudness target means little for a track that is mostly silence.
- With music: -16 to -14 LUFS over the film, true peak no higher than -1 dBTP, hits 3 to 6 dB above the bed at their moment.
- Stereo, 48 kHz, AAC at 192 kbit/s. The picture is copied, not encoded again.
- The same track serves both shapes, because they share one clock.

## What it writes

The silent files stay as they are. The versions with sound stand beside them as `video-horizontal-sound.mp4` and `video-vertical-sound.mp4`, so the user can compare and publish either. The mixed track and `SOUNDS.md` go into `source/`, and a generated track is kept there whole with its provider, model, prompt, date and terms page.

## Checks, on the finished MP4

- The picture stream is identical to the silent file's, and the sound is as long as the picture, give or take one audio frame.
- Decode the sound against the picture timestamps and find each hit's transient: it lies within one frame of its event. Report the largest error.
- Peak and loudness are read from the file and compared with the mix above.
- With music, no silent tail and no silent opening that the storyboard did not plan.
- Every sound has a line in `SOUNDS.md`, and every license there allows what the user is doing.

The report asks the user to listen once, on a phone, and names the moment worth checking.
