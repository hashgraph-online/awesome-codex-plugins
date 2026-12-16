# Prompt and usage examples

## Suggested prompts

**English**

- Use Kling Image 4.0 to generate a series of three images in one request. Show the same red panda in a vintage spacesuit exiting a space station through an airlock, drifting past a porthole, and turning to look at the blue Earth. Keep the panda's appearance and spacesuit consistent across all three images.
- Use Kling 4.5 Preview to generate a 30-second, 1080p cinematic video. A mech warrior drops from high above and slams into the ground. The shockwave instantly sends rubble and dust flying as the camera pushes in fast to emphasize the impact.
- Use Kling 4.0 Flash to create a 20-second, 720p video with my sneaker product photo as the first frame. Have the camera slowly orbit the shoe and hold on a close-up of the upper.
- Open my Kling AI motion library and show me previews of my saved motions. After I pick one, use a compatible motion control model to apply it to the subject image I provided and generate a video.
- Use Kling AI to create my first reusable Element named “Xiaobai” from the front and side views of my character, so I can keep the character consistent in future projects.

**简体中文**

- 使用可灵图片 4.0 一次生成 3 张连续组图。让同一只身穿复古宇航服的小熊猫依次从空间站出舱、掠过舷窗、转身望向蓝色地球
- 使用可灵 4.5 Preview 生成一段 30 秒、1080p 电影感视频：机甲战士从高空重砸地面，冲击波瞬间震开碎石与尘雾，镜头快速推近，充满力量感
- 使用可灵 4.0 Flash，把我提供的运动鞋商品图作为首帧，生成一段 20 秒、720p 的视频，镜头缓慢绕过鞋身，最后停在鞋面细节上
- 使用可灵AI查看动作库，预览已保存的动作；选定后，用可用的动作控制模型将该动作应用到我提供的主体图片生成视频
- 使用可灵AI将我提供的角色正面图和侧面图保存为第一个可复用主体，命名为“小白”，方便后续创作时保持角色一致

Kling 4.5 Preview (and 480p-to-1080p `draft_to_final_video` upgrades) is available to active Kling members only when exposed in live `who_am_i`. If the connected account is not an active member or live `who_am_i` does not expose it, do not silently swap models or submit a failing request—present two options before submitting: (1) subscribe or upgrade membership at `https://kling.ai/app/membership/membership-plan?r=26`, or (2) confirm a downgrade to an available live model in `who_am_i` such as Kling 4.0 (`kling-video-v4_0`, up to 30s/1080p) or Kling 4.0 Flash (`kling-video-v4_0_flash`, up to 20s/720p).

The image series example requires live support from `who_am_i` for Series Mode and the requested image count and resolution together. If a requested resolution such as `4K` or `8K` is unavailable, explain the limit and ask before changing resolution rather than silently downgrading.

## Natural-language requests

Text-to-video:

> Use Kling AI to create a 5-second, 16:9 cinematic video: outside a convenience store on a rainy night, a vintage motorcycle slowly pulls to a stop as the camera smoothly pushes in from a wide shot. Keep this turn active after submission until the result appears.

Image-to-video:

> Turn my attached image into a 5-second video. Keep the subject's identity, facial features, and clothing consistent; only let the camera slowly orbit from the left to the front. Use 720p.

Multi-shot VIDEO 3.0:

> Create a 7-second, four-shot product video: a 1.5-second wide establishing shot, a 2-second push-in on the product, a 2-second side orbit, and a 1.5-second hold on the brand detail. Enable multi-shot mode and use natural transitions between shots.

Text-to-image:

> Use Kling AI to create a 16:9 hero image for a poster: a transparent glass teapot in a minimalist white studio with soft side lighting and negative space for a headline on the right.

Immediate submission with explicit approval:

> Submit immediately without asking for confirmation again: use Kling AI to create a 5-second, 16:9, 720p single-shot video. Outside a convenience store on a rainy night, a vintage motorcycle slowly pulls to a stop.

Status check:

> Check the current status of this Kling generationId once. Do not poll repeatedly.

Motion-library browsing:

> List my saved motions with their names, IDs, and durations. Do not generate anything.

Motion control:

> Use my attached subject image with the motion named "Walking" from my library. Resolve the motion and show the supported model and final settings before submitting.

Element creation:

> Save these reference images as a reusable subject named "Blue sneaker". Show which image will be the cover and use the others as secondary views.

Element update:

> Update only the description of "Blue sneaker" to "Blue suede sneaker with white sole". Keep its cover, secondary images, and tags unchanged.

Element reuse:

> Use my "Blue sneaker" Element in a product image. Check its resource type and model compatibility first, and tell me if another source image is required.

Text-to-audio (professional mode with saved voice):

> Browse my Kling AI voice library, pick a calm female narrator voice, and prepare a professional-mode Audio 1.0 generation where she says "Welcome to today's show" over soft piano music so we can download separated stems or edit it later.

Audio edit and stem ZIP download:

> Take the completed professional audio work from that task, replace the narrator with a warm male official voice saying the same line while keeping the soft piano background, and once it finishes give me the WAV four-track ZIP download.

Personal voice creation and Omni video voice binding:

> Create a reusable personal voice named "Brand Host" from my attached 10-second voice clip, then prepare a 5-second Kling 4.0 Omni Reference video where the character in my portrait image speaks using that saved voice ID.

## Prompt construction

Prefer concrete direction in this order:

1. subject and setting
2. action or transformation
3. camera and shot structure
4. lighting and visual style
5. identity or consistency constraints
6. exclusions only when they prevent a likely failure

Avoid long lists of repeated negatives. For image-to-video, state what must
remain stable and what is allowed to move.

## User-facing submission summary

Use one compact block:

```text
Ready to submit: image-to-video · VIDEO 3.0 Turbo · 5 seconds · 720p · single shot
Action: keep the subject stable while the camera slowly orbits from the left to the front
Submission will consume Kling AI credits.
Reply "Confirm submission" to create one generation task.
```

After acceptance:

```text
The task was submitted once. Any follow-up will only query this generationId; it will not create another task.
You may end this conversation; the task will continue running on Kling AI.
```
