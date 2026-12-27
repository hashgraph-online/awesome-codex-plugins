# Imagera: image and video generation MCP server and skills

Generate and edit images, video, voice and music from Claude Code, Cursor, Codex, GitHub Copilot CLI, Gemini CLI and Grok CLI through the Imagera MCP server (`https://mcp.imagera.ai/mcp`, OAuth sign-in, no API key). Every run states its credit cost first, and `estimate_cost` quotes a request for free.

105 agent skills for [Imagera](https://imagera.ai): multi-step jobs (ID sheets, product photos, ads, films, websites) that an agent runs through the Imagera MCP server on your Imagera account, plus the base `imagera-media` skill for any single image, clip, voiceover or track a project needs.

## Install

One repo, every agent. Each install adds the Imagera MCP server and these skills; sign in with your Imagera account on first use.

| Agent | Install |
|---|---|
| Claude Chat & Cowork (one click) | [Install Imagera plugin in Claude](https://claude.ai/customize/plugins/new?marketplace=alexadams6ix%2Fimagera-skills&plugin=imagera) |
| Claude Code | `claude plugin marketplace add alexadams6ix/imagera-skills` then `claude plugin install imagera@imagera` |
| Codex | `codex plugin marketplace add alexadams6ix/imagera-skills`, then `/plugins` → imagera → Install |
| GitHub Copilot CLI | `copilot plugin marketplace add alexadams6ix/imagera-skills` then `copilot plugin install imagera@imagera` |
| Gemini CLI | `gemini extensions install https://github.com/alexadams6ix/imagera-skills` |
| Grok CLI | `grok plugin install https://github.com/alexadams6ix/imagera-skills --trust` |
| Cursor | Install from the Cursor marketplace, or add this repo under Dashboard → Plugins & MCPs → Add Marketplace |
| Any agent (skills only) | `npx skills add alexadams6ix/imagera-skills` |

Start with `imagera-media`: ask your agent for an image, clip, voiceover or track for your project.

Then add the Imagera MCP server (`https://mcp.imagera.ai/mcp`) to your agent and sign in with your Imagera account. Running a skill through MCP is included with every paid Imagera plan. Every run is quoted in credits first (`run_skill` with `confirm: false`) and starts only after you agree.

## Only the MCP server

No plugin needed: any MCP client can add `https://mcp.imagera.ai/mcp` (Streamable HTTP) and sign in with an Imagera account on first use.

| Agent | Add the server |
|---|---|
| Claude Code | `claude mcp add --transport http imagera https://mcp.imagera.ai/mcp` |
| OpenCode | `opencode mcp add imagera --url https://mcp.imagera.ai/mcp` |
| Amp | `amp mcp add imagera https://mcp.imagera.ai/mcp` |
| Factory Droid | `droid mcp add imagera https://mcp.imagera.ai/mcp --type http` |
| Cline | `cline mcp add imagera https://mcp.imagera.ai/mcp --transport http` |
| Goose | `goose session --with-streamable-http-extension "https://mcp.imagera.ai/mcp"` |
| Windsurf, Zed, Kiro, Warp, LM Studio, Amazon Q and other apps | add a server with the URL above, or this `mcp.json` entry: `{"mcpServers":{"imagera":{"url":"https://mcp.imagera.ai/mcp"}}}` |

Step-by-step for every client: https://imagera.ai/mcp

## Tools

| Tool | What it does | Cost |
|---|---|---|
| `check_credits` | Check credits | free |
| `estimate_cost` | Estimate cost | free |
| `check_job` | Check job | free |
| `list_skills` | List skills | free |
| `check_skill_run` | Check skill run | free |
| `list_identities` | List saved IDs | free |
| `generate_image` | Generate image | credits, stated before it runs |
| `edit_image` | Edit image | credits, stated before it runs |
| `upscale_image` | Upscale image | credits, stated before it runs |
| `detect_ai` | Detect AI image | credits, stated before it runs |
| `generate_video` | Generate video | credits, stated before it runs |
| `animate_image` | Animate image | credits, stated before it runs |
| `enhance_video` | Enhance video | credits, stated before it runs |
| `generate_3d_model` | Generate 3D model | credits, stated before it runs |
| `generate_auto` | Imagera Auto | credits, stated before it runs |
| `generate_voice` | Generate voice | credits, stated before it runs |
| `clone_voice` | Clone voice | credits, stated before it runs |
| `generate_music` | Generate music | credits, stated before it runs |
| `remove_background` | Remove background | credits, stated before it runs |
| `expand_image` | Expand image | credits, stated before it runs |
| `lip_sync` | Lip sync | credits, stated before it runs |
| `extend_video` | Extend video | credits, stated before it runs |
| `add_sound_effects` | Add sound effects | credits, stated before it runs |
| `dub_video` | Dub video | credits, stated before it runs |
| `face_swap` | Face swap | credits, stated before it runs |
| `reframe_video` | Reframe video | credits, stated before it runs |
| `product_photoshoot` | Product photoshoot | credits, stated before it runs |
| `character_recreate` | Recreate with character | credits, stated before it runs |
| `edit_video` | Edit video | credits, stated before it runs |
| `run_model` | Run a model | credits, stated before it runs |
| `find_models` | Find models | free |
| `list_creations` | List creations | free |
| `chat_with_model` | Chat with model | credits, stated before it runs |
| `compare_models` | Compare models | credits, stated before it runs |
| `run_skill` | Run skill | credits, stated before it runs |
| `save_identity` | Save ID | free |
| `research_brand` | Research brand | credits, stated before it runs |

## Skills

| Skill | Job | When to use |
|---|---|---|
| [`imagera-product-listing-set`](skills/imagera-product-listing-set/SKILL.md) | Product listing photos | Someone has a photo of a product and needs marketplace-ready listing images: a clean hero on white plus lifestyle shots. |
| [`imagera-product-ad-video`](skills/imagera-product-ad-video/SKILL.md) | Product ad video | Someone needs a short video ad for a product and has only a photo: an eight-second clip with their line read aloud and captioned. |
| [`imagera-ad-variations`](skills/imagera-ad-variations/SKILL.md) | Ad variations to test | Someone wants several genuinely different executions of one ad concept to test against each other. |
| [`imagera-ugc-talking-review`](skills/imagera-ugc-talking-review/SKILL.md) | Talking product review | Someone wants a phone-style video of a creator holding their product and talking about it, lip-synced and captioned. |
| [`imagera-photo-to-reel`](skills/imagera-photo-to-reel/SKILL.md) | Reel from a photo | Someone has a good photo and wants it moving as a vertical eight-second clip with music under it, for social. |
| [`imagera-ugc-style`](skills/imagera-ugc-style/SKILL.md) | UGC-style content | Create phone-native creator UGC stills and a handheld vertical clip that look filmed by a real customer. |
| [`imagera-talking-video`](skills/imagera-talking-video/SKILL.md) | Talking video | Turn one front-facing portrait photo and a short script into a lip-synced talking-head video with natural voice and captions. |
| [`imagera-storyboard-to-shots`](skills/imagera-storyboard-to-shots/SKILL.md) | Storyboard to shots | Someone has a scene idea and wants to see it as four framed shots, then as clips joined into one cut. |
| [`imagera-character-consistency`](skills/imagera-character-consistency/SKILL.md) | The same character in every shot | Someone needs one character to look the same across three different scenes, starting from a single clear photo. |
| [`imagera-social-set`](skills/imagera-social-set/SKILL.md) | A week of posts, one look | Someone needs a batch of social posts that share one palette, light and framing, so a profile grid reads as one set. |
| [`imagera-title-art`](skills/imagera-title-art/SKILL.md) | Thumbnail and poster | Someone needs a title set in lettering that reads right, as a 16:9 thumbnail and a 2:3 poster. |
| [`imagera-series-bible`](skills/imagera-series-bible/SKILL.md) | Set your show up once | Someone is starting a series and needs the kit every later shot is generated against: lead turnarounds, empty location plates and a title card. |
| [`imagera-explainer-with-voice`](skills/imagera-explainer-with-voice/SKILL.md) | Explainer with a voiceover | Someone needs to explain something without being on camera: their script read aloud in a natural voice, with a picture for each beat. |
| [`imagera-music-video`](skills/imagera-music-video/SKILL.md) | Music video | Someone wants a music video for a song idea: the song written and sung, three matched vertical shots, joined and set to it. |
| [`imagera-poster-with-real-text`](skills/imagera-poster-with-real-text/SKILL.md) | A poster whose words are spelled right | Someone needs a poster, flyer, banner or sign whose words must be spelled exactly right. |
| [`imagera-restore-and-upscale`](skills/imagera-restore-and-upscale/SKILL.md) | Rescue an old or low-quality photo | Someone has an old, small, blurry or damaged photo and wants it repaired and enlarged. |
| [`imagera-ai-director`](skills/imagera-ai-director/SKILL.md) | AI Director | Someone has a story and wants a character and shot sheet plus a film shot from it: 8 seconds, 3 cuts. |
| [`imagera-short-with-text`](skills/imagera-short-with-text/SKILL.md) | AI Director Short with Text | Someone wants a vertical short for Reels, TikTok or Shorts: a planned eight-second clip with their line as a voiceover and word-by-word captions. |
| [`imagera-cinema-camera-director`](skills/imagera-cinema-camera-director/SKILL.md) | Cinema Camera Director | Someone wants one cinematic shot built around a named camera move and lens: orbit, dolly zoom, FPV dive, bullet time, crash zoom, handheld tracking or a crane reveal. |
| [`imagera-vfx-motion-studio`](skills/imagera-vfx-motion-studio/SKILL.md) | VFX & World-Morph | Someone has a photo of a person or object and wants a short vertical clip with a visual effect: a world morph, liquid chrome, a time freeze, a hologram, explosive slow motion or a neon portal. |
| [`imagera-depth-guided-video`](skills/imagera-depth-guided-video/SKILL.md) | Depth & Structure Video | Someone has a photo of a building, room, landscape or object and wants the camera to move through it while every line and proportion stays true. |
| [`imagera-editorial-fashion-film`](skills/imagera-editorial-fashion-film/SKILL.md) | Editorial Fashion Film | Someone has one garment and wants an editorial lookbook of it being worn plus a short fashion film of the same look. |
| [`imagera-cinematic-website`](skills/imagera-cinematic-website/SKILL.md) | Cinematic Website | a website or landing page for one brand, product, person or project, where one continuous film can carry the opening |
| [`imagera-journey-website`](skills/imagera-journey-website/SKILL.md) | Journey Website | a website whose story moves through several distinct places or stages — a voyage, a tour, a process from raw material to product |
| [`imagera-product-film-website`](skills/imagera-product-film-website/SKILL.md) | Product Film Website | a product page where one physical product, from the user's own photo, turns on a studio set as the visitor scrolls |
| [`imagera-character-id`](skills/imagera-character-id/SKILL.md) | Character ID | Someone needs the same character to look identical across many images or videos — a reusable Character ID sheet, no training. |
| [`imagera-object-id`](skills/imagera-object-id/SKILL.md) | Object ID | Someone needs the same object to look identical across many images or videos — a reusable Object ID sheet, no training. |
| [`imagera-location-id`](skills/imagera-location-id/SKILL.md) | Location ID | Someone needs the same location to look identical across many images or videos — a reusable Location ID sheet, no training. |
| [`imagera-digital-id`](skills/imagera-digital-id/SKILL.md) | Digital product ID | Someone needs the same digital product to look identical across many images or videos — a reusable Digital product ID sheet, no training. |
| [`imagera-property-id`](skills/imagera-property-id/SKILL.md) | Property ID | Someone needs the same property to look identical across many images or videos — a reusable Property ID sheet, no training. |
| [`imagera-style-id`](skills/imagera-style-id/SKILL.md) | Style ID | Someone needs the same style to look identical across many images or videos — a reusable Style ID sheet, no training. |
| [`imagera-influencer-studio`](skills/imagera-influencer-studio/SKILL.md) | Influencer Studio | Build an AI influencer from 31 kinds of choices, or start from a photo. You get a Character ID sheet that keeps the same face in every image and video. |
| [`imagera-brand-studio`](skills/imagera-brand-studio/SKILL.md) | Marketing Brand Studio | Someone wants several finished static ads (image + headline + call to action) for a product, to test on Meta, TikTok or Google. |
| [`imagera-marketing-studio`](skills/imagera-marketing-studio/SKILL.md) | Marketing Studio | Someone wants one polished marketing image of their own product in a known style (studio, lifestyle, ad, poster, marketplace listing). |
| [`imagera-podcast-clip-ad`](skills/imagera-podcast-clip-ad/SKILL.md) | Podcast clip ad | Someone wants a podcast-style clip ad: a host at a microphone talking about their product, lip-synced and captioned. |
| [`imagera-virtual-try-on`](skills/imagera-virtual-try-on/SKILL.md) | Virtual try-on | Someone wants to see a specific person wearing a specific garment, as a photo. |
| [`imagera-try-on-video`](skills/imagera-try-on-video/SKILL.md) | Mirror try-on video | Someone wants a vertical mirror try-on video of a model wearing their garment, for a product page or a reel. |
| [`imagera-headshot-set`](skills/imagera-headshot-set/SKILL.md) | Headshots from a selfie | Someone wants professional headshots from one ordinary photo of themselves. |
| [`imagera-photo-dump`](skills/imagera-photo-dump/SKILL.md) | Photo dump | Someone wants a set of casual, phone-style photos of one person (often an AI influencer) to post together. |
| [`imagera-static-ad-pack`](skills/imagera-static-ad-pack/SKILL.md) | Static ad pack | Someone wants several still feed ads for one product, with their headline or offer set as real text. |
| [`imagera-unboxing-video`](skills/imagera-unboxing-video/SKILL.md) | Unboxing video | Someone wants a first-person unboxing clip of their product, with sound, for social or a product page. |
| [`imagera-product-asmr`](skills/imagera-product-asmr/SKILL.md) | Product ASMR clip | Someone wants a slow, satisfying ASMR-style close-up of their product with crisp sound. |
| [`imagera-clay-explainer`](skills/imagera-clay-explainer/SKILL.md) | Claymation explainer | Someone wants a playful clay-animation clip in which their product, as a clay character, shows one idea. |
| [`imagera-carousel-post`](skills/imagera-carousel-post/SKILL.md) | Carousel post | Someone wants an Instagram or LinkedIn carousel whose slide text is spelled exactly right. |
| [`imagera-hook-variants`](skills/imagera-hook-variants/SKILL.md) | Hook variants | Someone has a product and wants several different opening clips for an ad, to test which first second holds attention. |
| [`imagera-outfit-styling`](skills/imagera-outfit-styling/SKILL.md) | Outfit styling | Someone wants to see their own clothes styled on themselves for different occasions. |
| [`imagera-accessory-try-on`](skills/imagera-accessory-try-on/SKILL.md) | Accessory try-on | Someone wants to see glasses, a hat, jewellery or a bag on themselves before buying or selling it. |
| [`imagera-garment-flats`](skills/imagera-garment-flats/SKILL.md) | Garment flats | Someone needs technical flat drawings, colourways or construction details from a photo of a garment. |
| [`imagera-garment-design`](skills/imagera-garment-design/SKILL.md) | Garment from a sketch | A designer wants to see a sketched or referenced garment as a flat, a sample, worn, and in other colours. |
| [`imagera-flat-to-lookbook`](skills/imagera-flat-to-lookbook/SKILL.md) | Flat to lookbook | Someone has a technical flat and wants sample and lookbook photos before a garment is made. |
| [`imagera-seamless-print`](skills/imagera-seamless-print/SKILL.md) | Print and pattern | Someone wants a repeating textile print, colourways and a garment preview from one motif. |
| [`imagera-fabric-swap`](skills/imagera-fabric-swap/SKILL.md) | Fabric swap | Someone wants to see an existing garment made in a different fabric. |
| [`imagera-sneaker-concept`](skills/imagera-sneaker-concept/SKILL.md) | Sneaker concept | Someone wants to design an original sneaker and see it from every side. |
| [`imagera-jewellery-render`](skills/imagera-jewellery-render/SKILL.md) | Jewellery from a sketch | A jeweller wants a sketched piece shown as a realistic render, worn and boxed. |
| [`imagera-apparel-product-views`](skills/imagera-apparel-product-views/SKILL.md) | Apparel product views | A shop needs clean product views of a garment for its listing. |
| [`imagera-brand-trims`](skills/imagera-brand-trims/SKILL.md) | Labels and patches | A clothing brand wants to see its logo on patches, labels and tags. |
| [`imagera-hairstyle-try-on`](skills/imagera-hairstyle-try-on/SKILL.md) | Hairstyle try-on | Someone wants to see different haircuts on their own face before a salon visit. |
| [`imagera-makeup-looks`](skills/imagera-makeup-looks/SKILL.md) | Makeup looks | Someone wants to preview makeup looks on their own face. |
| [`imagera-nail-design-preview`](skills/imagera-nail-design-preview/SKILL.md) | Nail design preview | Someone wants to preview a nail design on their own hand. |
| [`imagera-tattoo-preview`](skills/imagera-tattoo-preview/SKILL.md) | Tattoo preview | Someone wants to preview a tattoo design on their own skin before getting it. |
| [`imagera-beauty-swatches`](skills/imagera-beauty-swatches/SKILL.md) | Beauty swatches | A beauty brand wants texture and shade swatch photos of a product. |
| [`imagera-ingredient-shots`](skills/imagera-ingredient-shots/SKILL.md) | Ingredient shots | A skincare, food or drink brand wants hero shots of a product with its ingredients. |
| [`imagera-room-styling`](skills/imagera-room-styling/SKILL.md) | Room styling | Someone wants to see an empty or furnished room styled in different looks. |
| [`imagera-time-of-day`](skills/imagera-time-of-day/SKILL.md) | Time of day | Someone wants a property, room or view shown at different times of day. |
| [`imagera-rental-listing-set`](skills/imagera-rental-listing-set/SKILL.md) | Rental listing set | A host or landlord wants listing photos and a details card from a room photo. |
| [`imagera-floor-plan-views`](skills/imagera-floor-plan-views/SKILL.md) | Floor plan to rooms | Someone wants to see a floor plan as furnished rooms. |
| [`imagera-remodel-preview`](skills/imagera-remodel-preview/SKILL.md) | Remodel preview | Someone has chosen products and wants to see their room remodelled with them. |
| [`imagera-floor-options`](skills/imagera-floor-options/SKILL.md) | Floor options | Someone is choosing between floors or tiles and wants to see each in their room. |
| [`imagera-ugc-photo-set`](skills/imagera-ugc-photo-set/SKILL.md) | UGC photo set | A brand wants casual creator-style photos of a person with its product. |
| [`imagera-packaging-design`](skills/imagera-packaging-design/SKILL.md) | Packaging concepts | Someone wants packaging concepts built around their logo. |
| [`imagera-label-mockups`](skills/imagera-label-mockups/SKILL.md) | Label mockups | Someone has finished label art and wants it shown on the real container. |
| [`imagera-range-variants`](skills/imagera-range-variants/SKILL.md) | Range variants | A brand wants to see a product extended into new flavours, shades or colours. |
| [`imagera-finish-options`](skills/imagera-finish-options/SKILL.md) | Finish options | A designer or brand wants to compare a product in different materials and finishes. |
| [`imagera-bundle-shots`](skills/imagera-bundle-shots/SKILL.md) | Bundle shots | A shop wants photos of several products sold together. |
| [`imagera-seasonal-campaign`](skills/imagera-seasonal-campaign/SKILL.md) | Seasonal campaign | A brand wants one product shown across seasons or events of the year. |
| [`imagera-product-angles`](skills/imagera-product-angles/SKILL.md) | Product angles | A shop wants a product shown from every side on white. |
| [`imagera-dish-photos`](skills/imagera-dish-photos/SKILL.md) | Dish photos | A restaurant or cook wants better photos of a dish from a phone shot. |
| [`imagera-menu-design`](skills/imagera-menu-design/SKILL.md) | Menu design | A restaurant or café wants a menu designed with its exact dishes and prices. |
| [`imagera-car-listing-photos`](skills/imagera-car-listing-photos/SKILL.md) | Car listing photos | Someone selling a car wants cleaner listing photos from one picture. |
| [`imagera-floral-showcase`](skills/imagera-floral-showcase/SKILL.md) | Flower arrangement shots | A florist wants an arrangement shown in several settings for a site or social. |
| [`imagera-banner-sizes`](skills/imagera-banner-sizes/SKILL.md) | Banner sizes | Someone needs one banner design in several shapes for web, social and stories. |
| [`imagera-merch-mockups`](skills/imagera-merch-mockups/SKILL.md) | Logo merch mockups | A brand wants to see its logo on merchandise before ordering. |
| [`imagera-shopfront-sign`](skills/imagera-shopfront-sign/SKILL.md) | Shop sign mockups | A shop owner wants to see signage with their logo on their own premises. |
| [`imagera-poster-languages`](skills/imagera-poster-languages/SKILL.md) | Poster in other languages | Someone has a poster and wants the same design with its words in other languages. |
| [`imagera-invitation-suite`](skills/imagera-invitation-suite/SKILL.md) | Invitation suite | Someone wants a matching invitation, save-the-date and menu card with their exact wording. |
| [`imagera-book-cover-set`](skills/imagera-book-cover-set/SKILL.md) | Book cover set | An author wants a book cover with the title and name set exactly, plus mockups. |
| [`imagera-class-promo-set`](skills/imagera-class-promo-set/SKILL.md) | Class promo set | A studio or coach wants promo images for a class. |
| [`imagera-release-artwork`](skills/imagera-release-artwork/SKILL.md) | Release artwork | A musician wants cover art, a poster and merch for a release. |
| [`imagera-photo-to-anime`](skills/imagera-photo-to-anime/SKILL.md) | Photo to anime | Someone wants their photo redrawn in anime, manga and chibi styles. |
| [`imagera-cartoon-3d`](skills/imagera-cartoon-3d/SKILL.md) | 3D cartoon me | Someone wants their photo turned into a 3D animated character and figure. |
| [`imagera-pet-portraits`](skills/imagera-pet-portraits/SKILL.md) | Pet portraits | Someone wants artistic portraits of their pet. |
| [`imagera-camera-angles`](skills/imagera-camera-angles/SKILL.md) | Camera angles | A filmmaker has one frame and wants coverage of the same moment from other angles. |
| [`imagera-orbit-slow-motion`](skills/imagera-orbit-slow-motion/SKILL.md) | Slow-motion orbit | Someone wants a glossy slow-motion clip of themselves with the camera circling them. |
| [`imagera-ad-remake`](skills/imagera-ad-remake/SKILL.md) | Ad remake | Remake a winning ad concept for a new product, creator, setting or audience. |
| [`imagera-pgc-presenter`](skills/imagera-pgc-presenter/SKILL.md) | Studio presenter video frames | Produce polished studio-lit presenter explainers, product reviews or spokesperson videos with matching B-roll. |
| [`imagera-brand-commercial`](skills/imagera-brand-commercial/SKILL.md) | Brand commercial (TVC) | Plan and produce a cinematic 15–30 second brand commercial or launch film from a brief and optional product photo. |
| [`imagera-performance-ads`](skills/imagera-performance-ads/SKILL.md) | Performance ad pack | Create paid social performance ads across 9:16 Stories/Reels, 3:4 feed and 1:1 placements from a product photo. |
| [`imagera-product-listing-video`](skills/imagera-product-listing-video/SKILL.md) | Product listing video | Create product-detail gallery videos for Amazon, Shopify or e-commerce listings from one product photo. |
| [`imagera-shot-plan`](skills/imagera-shot-plan/SKILL.md) | Multi-angle shot plan | Plan a consistent multi-shot sequence (wide, medium, close-up, hero) and preview visual keyframes before rendering video. |
| [`imagera-video-resize`](skills/imagera-video-resize/SKILL.md) | Multi-ratio video & frame resize | Adapt an existing video clip or hero frame into 9:16 vertical, 4:5 feed, 1:1 square or 16:9 widescreen. |
| [`imagera-faceless-video`](skills/imagera-faceless-video/SKILL.md) | Faceless short video scenes | Create faceless explainers, dark-history stories, documentaries or educational Shorts/Reels without showing a face on camera. |
| [`imagera-youtube-thumbnail`](skills/imagera-youtube-thumbnail/SKILL.md) | YouTube thumbnail pack | Create high-CTR YouTube thumbnails and video covers with controlled A/B variants and optional face/identity preservation. |
| [`imagera-product-photoshoot`](skills/imagera-product-photoshoot/SKILL.md) | Multi-mode product photoshoot | Run a brand-quality multi-mode product photoshoot (studio, lifestyle, hands close-up, hero banner, conceptual CGI) from one product photo. |
| [`imagera-marketplace-cards`](skills/imagera-marketplace-cards/SKILL.md) | Marketplace product cards | Build a complete set of marketplace product cards (compliant pure-white main image, secondary feature cards and A+ visuals). |
| [`imagera-brand-kit`](skills/imagera-brand-kit/SKILL.md) | Visual brand identity kit | Create or extend a complete visual brand identity kit: logo lockups, colour palette board, stationery, packaging and social header. |

Browse and run them on the web: https://imagera.ai/skills

Privacy policy: https://imagera.ai/privacy · Support: https://imagera.ai/support · License: MIT (see LICENSE)

Generated from the Imagera skill catalog (`npm run gen:skills-repo`). Edit the catalog, not these files.
