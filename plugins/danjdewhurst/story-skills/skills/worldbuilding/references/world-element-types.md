# World Element Types Reference

## Location and faction changes

Keep opening values. Record later location or faction changes in story order:

```yaml
progressions:
  - from: chapter-10
    field: status
    value: occupied
  - from: chapter-10
    field: controlled-by
    value: lord-maren
```

Start at first applicable chapter (planned allowed). Use kebab-case scalar fields only and valid faction types/statuses. Describe events naturally in body. Apply only changes through target chapter. Location `setting` must be `interior`, `exterior` or `both`. No system or artifact progressions. Use `object-state` and scene `state-changes` for artifacts.

When building a world element, use these prompts to ensure thorough coverage for each type.

## Magic System

Key questions to address:
- What is the source of magic? (innate, learned, divine, natural, artifact-based)
- Who can use it? (everyone, select few, specific bloodlines, trained practitioners)
- What does it cost? (energy, health, materials, sanity, lifespan)
- What are the hard limits? (cannot raise dead, cannot create matter, etc.)
- How is it perceived socially? (revered, feared, regulated, mundane)
- What are the categories/schools/disciplines?

## Political System

Key questions to address:
- What is the power structure? (monarchy, democracy, oligarchy, theocracy, tribal)
- How is power transferred? (hereditary, elected, conquered, appointed)
- What factions exist and what do they want?
- What laws matter to the story?
- What is the relationship between regions/nations?
- What tensions or conflicts exist?

## Technology System

Key questions to address:
- What is the general technology level? (stone age, medieval, industrial, modern, futuristic)
- What technologies are unusually advanced or absent?
- How does technology interact with other systems (e.g., magic)?
- Who controls key technologies?
- What are the societal impacts of key technologies?

## Religion System

Key questions to address:
- What deities or spiritual forces exist? (real or believed)
- What are the major religious institutions?
- How does religion interact with political power?
- What rituals, holidays, or practices matter to the story?
- Are there religious conflicts or schisms?

## Economic System

Key questions to address:
- What is the currency and trade system?
- What are the major industries and resources?
- What is the wealth distribution?
- What economic tensions drive conflict?
- How does the economy interact with other systems?

## Military System

Key questions to address:
- How are armed forces organized?
- What weapons, tactics, and strategies are used?
- What is the relationship between military and political power?
- What recent or ongoing conflicts exist?
- How does military service affect social standing?

## Social System

Key questions to address:
- What are the social classes or castes?
- How is social mobility achieved (or prevented)?
- What are the gender roles and family structures?
- What cultural values dominate?
- What social tensions exist?

## Education System

Key questions to address:
- How is knowledge transmitted? (apprenticeship, schools, oral tradition, magical)
- Who has access to education? (everyone, elite, specific guilds/orders)
- What institutions exist? (academies, temples, guilds, military schools)
- How does education intersect with social class?
- What knowledge is forbidden or restricted?
