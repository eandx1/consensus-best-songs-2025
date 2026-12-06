# Consensus Best Songs 2025

🔗 **Live Site:** [https://bestsongs2025.com/](https://bestsongs2025.com/)

<a href="https://bestsongs2025.com/"><img src="./og-image.png" width="50%" alt="Image of the site"></a>

## Table of Contents

- [About](#about)
- [Analysis](#analysis)
- [🏗️ Project Structure](#project-structure)
- [🛠️ Technical Choices](#technical-choices)
- [Development Quirks](#development-quirks)
- [AI Development Journey](#ai-development-journey)
- [🤖 Claude Code Setup](#-claude-code-setup)
- [🧪 Testing](#-testing)
- [👤 Contact](#-contact)

## About

This project is the result of a yearly personal obsession: figuring out how to prioritize the latest music based on "Best Songs of 2025" lists from a wide variety of publications. I love finding new music that I wouldn't have discovered otherwise.

It was also a good excuse to experiment with a variety of AI models and tools for Python development, data analysis, and frontend work.

I scraped around 28 song lists and did the following:

- **Canonicalization**: Used the Spotify search API (with [Spotipy](https://spotipy.readthedocs.io/en/latest/)) to find IDs and canonical artist and song names
- **YouTube Matching**: Looked up YouTube Music and YouTube IDs (via ytmusicapi)
- **Quote Extraction**: Ran reviews through Claude Haiku or Sonnet to distill down to a quote per source

I then developed a ranking engine with a variety of knobs -- source weights, how much to value a rank #1 song over a #10, how to give boosts to songs that cross publication types or are mentioned on a large number of lists, and more.

The resulting site lets you view the result of that ranking, but you can customize the knobs and share your own, instead. You can also filter by minimum source count or rank cutoff to focus on consensus picks or deep cuts. Export your personalized ranking as a YouTube playlist or download it as a CSV to import into your favorite streaming service.

## Analysis

### Overall

Counting NPR as one source with a review count of 125:

- Unique songs: `881`
- Songs with only 1 review: `661`
- Total song reviews: `1438`
- Average reviews per source: `51.36`
- Median reviews per source: `49.0`
- Total sources: `28`
- Total ranked sources: `22`
- Total unranked sources: `6`

#### Reviews per song

| Top N     | Average reviews per song | Median reviews per song |
| :-------- | :----------------------- | :---------------------- |
| Top 5     | 13.00                    | 13.00                   |
| Top 10    | 11.00                    | 10.00                   |
| Top 25    | 8.88                     | 9.00                    |
| Top 50    | 6.92                     | 6.00                    |
| Top 100   | 5.16                     | 5.00                    |
| Top 200   | 3.48                     | 3.00                    |
| Top 500   | 2.11                     | 1.00                    |
| All (881) | 1.63                     | 1.00                    |

<img src="./images/list_count_histogram.svg" width="80%" alt="Histogram of reviews per song">

With NPR back as 2 non-overlapping sources:

| Mentions (list_count) | Number of Songs | % of Total Songs |
| :-------------------- | :-------------- | :--------------- |
| 1                     | 661             | 75.03%           |
| 2                     | 113             | 12.83%           |
| 3                     | 40              | 4.54%            |
| 4                     | 15              | 1.70%            |
| 5                     | 18              | 2.04%            |
| 6                     | 12              | 1.36%            |
| 7                     | 4               | 0.45%            |
| 8                     | 4               | 0.45%            |
| 9                     | 6               | 0.68%            |
| 10                    | 4               | 0.45%            |
| 12                    | 1               | 0.11%            |
| 13                    | 1               | 0.11%            |
| 14                    | 1               | 0.11%            |
| 16                    | 1               | 0.11%            |

<img src="./images/source_exclusivity_analysis.svg" alt="Number of multiply cited vs single citation songs per source">

Surprisingly, most songs only have 1 source! This is driven mainly by how some sources provided very long lists but it's also interesting to see that some sources like Gorilla vs. Bear had more esoteric picks.

[Full list of exclusive songs per source here.](EXCLUSIVE_SONGS.md)

It seems to hold surprisingly true even at the artist level, shown in the image below.

Perhaps these days with the vast availability of music, publications can really deep dive into niches?

<img src="./images/artist_exclusivity_analysis.svg" alt="Number of multiply cited vs single citation artists per source">

#### Unique Artists

- Unique artist (including collaborators) strings: `683`
- Unique primary artist IDs (1st listed Spotify artist): `628`

#### Primary artists with at least 5 cited songs

| primary_artist_name | song_count | songs                                                                                                                                                                                                                               |
| :------------------ | :--------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Lorde               | 7          | Current Affairs · David · Favourite Daughter · Hammer · Man Of The Year · Shapeshifter · What Was That                                                                                                                              |
| Miley Cyrus         | 6          | Dream As One - from Avatar: Fire and Ash · Easy Lover · End of the World · Every Girl You've Ever Loved (feat. Naomi Campbell) · Pretend You're God · Walk of Fame (feat. Brittany Howard)                                          |
| Geese               | 6          | Au Pays du Cocaine · Getting Killed · Husbands · Long Island City Here I Come · Taxes · Trinidad                                                                                                                                    |
| ROSALÍA             | 6          | Berghain · Divinize · La Perla · La Rumba Del Perdón · Porcelana · Reliquia                                                                                                                                                         |
| FKA twigs           | 6          | Drums of Death · Girl Feels Good · HARD · Room of Fools · Stereo Boy · Striptease                                                                                                                                                   |
| Cardi B             | 6          | Bodega Baddie · ErrTime · Imaginary Playerz · Magnet · Outside · Pretty & Petty                                                                                                                                                     |
| Oklou               | 5          | blade bird · obvious · take me by the hand · thank you for recording · viscus (feat. FKA twigs)                                                                                                                                     |
| Addison Rae         | 5          | Fame is a Gun · Headphones On · High Fashion · Money is Everything · Times Like These                                                                                                                                               |
| Clipse              | 5          | Chains & Whips · F.I.C.O. · P.O.V. · So Be It · The Birds Don't Sing                                                                                                                                                                |
| Playboi Carti       | 5          | ALIVE · EVIL J0RDAN · LIKE WEEZY · OLYMPIAN · OPM BABI                                                                                                                                                                              |
| Turnstile           | 5          | BIRDS · LIGHT DESIGN · LOOK OUT FOR ME · NEVER ENOUGH · SOLE                                                                                                                                                                        |
| Blood Orange        | 5          | Mind Loaded (feat. Caroline Polachek, Lorde & Mustafa) · Somewhere in Between · The Field (feat. The Durutti Column, Tariq Al-Sabir, Caroline Polachek & Daniel Caesar) · Vivid Light · Westerberg (feat. Eva Tolkin & Liam Benzvi) |
| Justin Bieber       | 5          | DAISIES · DEVOTION · FIRST PLACE · GO BABY · YUKON                                                                                                                                                                                  |
| Wednesday           | 5          | Elderberry Wine · Pick Up That Knife · The Way Love Goes · Townies · Wound Up Here (By Holdin On)                                                                                                                                   |
| billy woods         | 5          | A Doll Fulla Pins · BLK XMAS · Corinthians · Misery · Waterproof Mascara                                                                                                                                                            |

[Full artist and song lists here.](ARTISTS.md)

#### Media Links

- Total songs: `881`
- Songs with Spotify URL: `869` (`98.64%`)
- Songs with YouTube URL: `407` (`46.20%`)
- Songs with YouTube Music URL: `873` (`99.09%`)
- Songs with Apple Music URL: `873` (`99.09%`)

#### Most Frequently Listed Songs

| artist                       | name                 | list_count |
| :--------------------------- | :------------------- | :--------- |
| Chappell Roan                | The Subway           | 16         |
| PinkPantheress               | Illegal              | 14         |
| Lady Gaga                    | Abracadabra          | 13         |
| Olivia Dean                  | Man I Need           | 12         |
| Sabrina Carpenter            | Manchild             | 10         |
| RAYE                         | WHERE IS MY HUSBAND! | 10         |
| Kehlani                      | Folded               | 10         |
| Dijon                        | Yamaha               | 10         |
| Tate McRae                   | Sports car           | 9          |
| ROSALÍA, Björk, & Yves Tumor | Berghain             | 9          |

#### Ranked Sources

| name                                                                                                                         | songs | default weight | category              |
| :--------------------------------------------------------------------------------------------------------------------------- | :---- | :------------- | :-------------------- |
| [Billboard (Staff Picks)](https://www.billboard.com/lists/best-songs-2025)                                                   | 100   | 0.70           | 📡 Mainstream         |
| [Buzzfeed](https://www.buzzfeed.com/andrewfirriolo/favorite-songs-of-2025)                                                   | 25    | 0.50           | 📡 Mainstream         |
| [Complex](https://www.complex.com/music/a/dimassanfiorenzo/best-songs-2025)                                                  | 50    | 0.90           | ⚡ Tastemakers        |
| [Consequence](https://consequence.net/list/200-best-songs-of-2025-annual-report/)                                            | 200   | 0.80           | ⚡ Tastemakers        |
| [Crack Magazine](http://crackmagazine.net/article/list-article/best-tracks-2025/)                                            | 25    | 0.70           | 🧪 Specialists        |
| [Dazed](https://www.dazeddigital.com/music/article/69273/1/20-best-tracks-of-2025-ranked-ethel-cain-smerz-esdeekid-fakemink) | 20    | 0.60           | 🧪 Specialists        |
| [Entertainment Weekly](https://ew.com/the-10-best-songs-of-2025-11864116)                                                    | 10    | 0.50           | 📡 Mainstream         |
| [Gorilla vs. Bear](https://www.gorillavsbear.net/gorilla-vs-bears-songs-of-2025/)                                            | 33    | 0.90           | ⚡ Tastemakers        |
| [LA Times](https://www.latimes.com/entertainment-arts/music/story/2025-12-04/25-best-songs-of-2025)                          | 25    | 1.00           | 🏛️ Critical Authority |
| [NME](https://www.nme.com/lists/end-of-year/best-songs-2025-3912937)                                                         | 50    | 0.80           | ⚡ Tastemakers        |
| [New York Times (Jon Caramanica)](https://www.nytimes.com/2025/12/07/arts/music/best-songs-2025.html)                        | 20    | 1.00           | 🏛️ Critical Authority |
| [New York Times (Lindsay Zoladz)](https://www.nytimes.com/2025/12/07/arts/music/best-songs-2025.html)                        | 20    | 1.00           | 🏛️ Critical Authority |
| [Paste](https://www.pastemagazine.com/music/best-songs/the-100-best-songs-of-2025)                                           | 100   | 0.70           | ⚡ Tastemakers        |
| [Pitchfork](https://pitchfork.com/features/lists-and-guides/best-songs-2025/)                                                | 100   | 1.00           | ⚡ Tastemakers        |
| [Rolling Stone](https://www.rollingstone.com/music/music-lists/best-songs-of-2025-1235468614)                                | 100   | 1.00           | 🏛️ Critical Authority |
| [Slant](http://slantmagazine.com/music/the-50-best-songs-of-2025/)                                                           | 50    | 0.90           | ⚡ Tastemakers        |
| [Stereogum](https://stereogum.com/2480811/the-50-best-songs-of-2025/lists/year-in-review/2025-in-review)                     | 50    | 0.70           | ⚡ Tastemakers        |
| [The FADER](https://www.thefader.com/2025/12/09/best-songs-2025)                                                             | 51    | 0.90           | ⚡ Tastemakers        |
| [The Guardian](https://www.theguardian.com/music/ng-interactive/2025/dec/03/the-20-best-songs-of-2025)                       | 22    | 0.90           | 🏛️ Critical Authority |
| [The Quietus](https://thequietus.com/tq-charts/tracks-of-the-year/the-quietus-tracks-of-the-year-2025/)                      | 50    | 0.70           | 🧪 Specialists        |
| [USA Today](https://www.usatoday.com/story/entertainment/music/2025/12/17/best-songs-2025-ranking/87703729007/)              | 10    | 0.50           | 📡 Mainstream         |
| [Vulture](https://www.vulture.com/article/best-songs-2025.html)                                                              | 10    | 1.00           | 🏛️ Critical Authority |

#### Unranked Sources

| name                                                                                                                      | songs | default weight | shadow rank | category              |
| :------------------------------------------------------------------------------------------------------------------------ | :---- | :------------- | :---------- | :-------------------- |
| [Associated Press](https://apnews.com/article/best-songs-2025-6a4712aa815b7554790ff28fbdff220b)                           | 10    | 0.60           | 5.50        | 📡 Mainstream         |
| [ELLE](https://www.elle.com/culture/music/a65322446/best-songs-of-2025/)                                                  | 48    | 0.50           | 24.50       | 📡 Mainstream         |
| [NPR Top 125](https://www.npr.org/nx-s1-5619849)                                                                          | 100   | 1.00           | 75.50       | 🏛️ Critical Authority |
| [NPR Top 25](https://www.npr.org/nx-s1-5616663)                                                                           | 25    | 1.00           | 13.00       | 🏛️ Critical Authority |
| [Rough Trade](https://blog.roughtrade.com/gb/the-best-songs-of-2025/)                                                     | 63    | 0.60           | 32.00       | 🧪 Specialists        |
| [The Independent](https://www.the-independent.com/arts-entertainment/music/features/the-best-songs-of-2025-b2884545.html) | 10    | 0.60           | 5.50        | 📡 Mainstream         |
| [Variety](https://variety.com/lists/best-songs-2025)                                                                      | 61    | 0.50           | 31.00       | 📡 Mainstream         |

NPR provided two overlapping lists -- their top 25 and their top 125. I split this into two non-overlapping unranked lists, one for the top 25 and the other for the bottom 100.

### Ranking

Using the default ranking (which uses consensus mode):

#### List Count vs Score

<img src="./images/consensus_step_ladder.svg" width="100%" alt="Consensus Step Ladder plot of normalized score versus number of lists">

- Score spread even at lower list counts
- A few songs with very high scores driven by number of list counts at the top of the range

#### Consensus Mode vs Conviction Mode

The site defaults to Consensus mode, but you can choose to use a power law decay formula, instead, to try to give more favor to critical passion over appearing on more lists. Here's a plot showing a possible Conviction mode setup with extra boosts for #1s with cluster and consensus boosts down to 0%:

<img src="./images/consensus_vs_conviction.svg" width="100%" alt="Consensus vs Conviction Mode plot for top 100">

##### How to read this chart

- **The Diagonal (Perfect Alignment)**: Undisputed hits regardless of model, performing similarly either way
- **The red zone (Conviction picks)**: These tracks may have appeared on fewer total lists, but the publications that included them ranked them extremely high (often #1 or #2)
- **The blue zone (Consensus picks)**: These tracks may have appeared on a majority of lists but potentially at lower ranks

##### Notes

- For the best songs of the year, the top 10 are mostly unchanged
- The red dots might be more interesting for discovering new sounds!

<img src="./images/rank_divergence_dumbbell.svg" width="100%" alt="Rank Divergence for Top 100">

##### Parameter Calibration & Mode Stability

To evaluate the default decay constants (`K = 20` and `P = 0.55`) without circularly comparing against a pre-selected baseline, [`parameter_sensitivity.py`](python/notebooks/parameter_sensitivity.py) runs **300 Monte Carlo split-half trials**—randomly dividing the 28 publications into two disjoint halves of 14 and measuring out-of-sample agreement (`Top-10 Overlap` and `Rank-Biased Overlap @ 25`), alongside local parameter plateaus and single-list outlier guardrails:

<img src="./images/consensus_k_sensitivity.svg" width="100%" alt="Consensus Mode K Sensitivity and Split-Half Reliability">

- **Consensus Smoothing (`K = 20`)**:
  - **Inverted-U Out-of-Sample Reliability**: Split-half agreement peaks across `K = 15–30` (`43.8%` Top-10 overlap; `RBO@25 = 40.4`). Below `K = 10`, single-critic `#1` picks create high cross-sample variance; above `K = 50`, reliability drops again because tail placements (`#80–#100`) flatten toward top picks and dilute rank signal.
  - **Exact Outlier Cutoff & Wide Plateau**: `K = 20` is the smallest integer where **zero** single-review songs (`list_count = 1`) enter the Top 100 (the highest lands at `#101`, whereas `K = 19` lets one in at `#100`), while preserving `13/100` rank-driven differences from naive flat list-counting. It also sits inside a wide local plateau where the Top-10 set is 100% invariant from `K = 19` to `K = 88` (and exact Top-10 order is unchanged from `K = 20` to `K = 33`).

<img src="./images/conviction_p_sensitivity.svg" width="100%" alt="Conviction Mode P Sensitivity and Tradeoff">

- **Conviction Steepness (`P = 0.55`)**:
  - **Intensity vs. Reliability Tradeoff**: Unlike `K`, increasing `P` trades cross-sample reliability monotonically for curatorial intensity. For `P ≤ 0.40`, Conviction collapses onto Consensus (`0` new songs in the Top 50 at `P = 0.40`), defeating the purpose of a separate mode; for `P ≥ 0.80`, single-list `#1` outliers (cited by 1 publication, omitted by 27) breach the Top 25.
  - **The Passion Elbow**: `P = 0.55` sits on the conservative side of the `0.50–0.70` elbow—lifting genuine multi-list `#1` passion picks (such as Cameron Winter's *Love Takes Miles*, *LV Sandals*, and Nourished by Time's *Max Potential*) into the Top 25 (`11` new songs in the Top 100) while keeping zero single-list songs out of the Top 25 and holding the first single-list `#1` right at the edge of the Top 50 (`#49`).

### Publications

Looking at overlap of both songs and artists by publication:

<img src="./images/normalized_overlap_matrix.svg" width="100%" alt="Publication Song Overlap for Top 100">

<img src="./images/artist_overlap_matrix_red_final.svg" width="100%" alt="Publication Song Overlap at Artist Level">

### Categories

<img src="./images/category_crossover_sankey.svg" width="70%" alt="Contributions to the top 10 from the different categories">

<a id="project-structure"></a>
## 🏗️ Project Structure

The project is built as a lightweight, static web application with no build steps or complex frameworks.

- **`index.html`**: The main entry point using semantic HTML and Pico CSS
- **`script.js`**: Handles data loading, the ranking engine logic, state management, and DOM rendering
- **`data.json`**: The single source of truth containing:
  - Configuration (ranking parameters, boosters, cluster metadata)
  - Source definitions (weights, URLs, categories)
  - Song data (artists, titles, media IDs, and source citations)

<a id="technical-choices"></a>
## 🛠️ Technical Choices

- **Static Data**: Chosen for simplicity and ease of hosting. The entire application runs in the browser in plain JavaScript with no backend or build steps
- **[Pico CSS](https://picocss.com/)**: A minimal, semantic-first CSS framework that provides a clean "dark mode" aesthetic. I know little of UI or frontend design, so this helped save me from myself
- **URL State Sync**: All ranking parameters (decay rates, boosters, weights) are synchronized to the URL query string, making specific ranking configurations shareable
- **Lite YouTube**: Uses the [lite-youtube](https://github.com/justinribeiro/lite-youtube) web component for fast video embeds
- **Hosting Solution**: Initially I just used Github Pages but decided to move to Vercel with an actual domain name for fun

## Development Quirks

### Data Cleaning

- **Manual Overrides**: I manually corrected or specified around 30 song/artist names to work around Spotify search failures, including songs simply missing from Spotify
- **Matching Heuristics**: Spotify, YouTube, and YouTube Music results were vetted with surprisingly good comparison heuristic functions Gemini 3 Pro helped me with, often using [RapidFuzz](https://pypi.org/project/RapidFuzz/). Many of the review sites also linked to official videos or Spotify tracks, which I leveraged

### Shadow Ranks 👻

Not all lists are ranked. For unranked lists, I assigned a **Shadow Rank** (a [midrank](https://en.wikipedia.org/wiki/Ranking#Fractional_ranking_(1_2.5_2.5_4))) at the midpoint of the list's length so that appearing on a selective unranked Top 10 counts for more than appearing on an unranked Top 60. For example, [Variety's The Best Songs of 2025](https://variety.com/lists/best-songs-2025/) has 61 unranked songs, giving a midpoint of:
$$(1 + 61) / 2 = 31$$

NPR produced two overlapping unranked lists -- ["The 25 Best Songs of 2025"](https://www.npr.org/2025/12/09/nx-s1-5616663/the-25-best-songs-of-2025) and their full ["The 125 Best Songs of 2025"](https://www.npr.org/nx-s1-5619849). To reflect those tiers accurately without double counting, I split them into two non-overlapping sources: one for the top 25 with shadow rank $(1 + 25) / 2 = 13$, and one for the remaining 100 with shadow rank $(26 + 125) / 2 = 75.5$.

> **Mathematical note:** Because both rank-decay curves are convex (steep near `#1`, flatter in the tail), plugging in the midpoint rank yields slightly fewer points per song than averaging the scores across ranks $1 \dots N$ (by [Jensen's inequality](https://en.wikipedia.org/wiki/Jensen%27s_inequality)). In default Consensus mode (`K = 20`), this difference is small (~4%–6% on Top 10–25 lists). In Conviction mode (`P = 0.55`), it discounts unranked lists more noticeably (~20%–27%)—which fits the spirit of Conviction mode: publications that decline to name a `#1` pick naturally carry less "top-pick obsession" weight than ranked lists, though every shadow rank remains adjustable in the Tune menu.

### 🏷️ Category Decisions

I wanted to have some notion of crossover hits, letting me boost songs that appeared on multiple types of publications. These are still a work in progress and only used for one boost that can be disabled.

The categories are currently:

- **🏛️ Critical Authority**: Essential critical voices from major institutions known for depth, rigorous standards, and long-standing industry trust.
- **⚡ Tastemakers**: Digital trendsetters and established indie mainstays driving the current musical conversation.
- **🧪 Specialists**: Niche expert curators focused on deep cuts, avant-garde discoveries, and specific genre depth.
- **📡 Mainstream**: High-frequency media outlets and lifestyle sources tracking mass cultural appeal and global broadcasting trends.

### ⚖️ Source Weights

This is really where the subjectivity comes in on top of that of the reviewers! I set the default weights to favor authoritative critical voices while also trying to make sure I didn't completely miss genres and niches. My biases and preferences are certainly in there! The mainstream definitely still comes in heavily, though.

This is where I wanted to give the user full control. They can change the weights and everything is updated in the URL so they can share their own lists.

## AI Development Journey

### Web Chatbots: Gemini 3 Pro

While coding in the notebook, I chatted with [Gemini 3 Pro](https://deepmind.google/models/gemini/pro/) usually in its Thinking mode on the web, getting tips and code for web scraping, parsing, and ranking. All the modern chatbots I've tried are extremely impressive, but there are still problems. Here are the ones I encountered with Gemini 3 Pro:

- **Context changes are hard**: After a long-running chat where we'd discussed and made many decisions, I'd sometimes switch to a new chat to dig into the finer points of one choice, giving it some ramp-up context first. In the new chat, it would essentially tell me how bad the decision I'd made with it in the other chat was, when it had seemed quite satisfied over there!

  If it wasn't a topic I already knew well, it was hard to know if the decision was _actually_ bad -- perhaps because I'd steered it into sycophancy due to my obsession with pros/cons and edge cases -- or the new chat only thought it was bad because I hadn't given it enough context on why the decision was made that way. I suspect this still also happens when tools need to compress the context and lose some detail.

- **Stale information**: Until near the end of the project, I hadn't run into a situation where it really led me astray, but then I asked it about developing a feature to let users export their top N songs to a YouTube playlist. It knew the real heavy weight solution was with OAuth and a supported Google API, but I'd thought one could create an unnamed playlist just by putting some video IDs in a URL for the user. Indeed, you can still sort of do that, but on desktop it appears YouTube has removed the button to save the playlist.
  Gemini was convinced you could click on something to do so or use a variety of other non-working URL format hacks, no matter how much evidence I gave it to the contrary. I wanted it to work, too, Gemini!
- **Code snippets to save on generation**: I do not know JavaScript or CSS well. Gemini would sometimes give me a great starting point but if I asked it to refine something, it would start giving me pieces and I'd have to ask it to regenerate the whole file for me. It'd do so, but other bits would often change in the process.
- **Inauthentic names**: Gemini frequently gave proper names to the ranking models we discussed. It made me think they were well-known, standard solutions. Then, later, I'd go search for a name and find it apparently wasn't real or at least not widely known.

### Cursor

This was my first experience with Cursor. A few thoughts:

- **Enthusiasm**: Much like Claude Code, the Cursor agent chat interface _wants to do stuff_. It doesn't feel like a great place to _discuss_ a solution, which is why I continued to use Gemini on the web. Asking about something in the agent chat tended to result in it going off and building something. I did love that when I asked it to do something, though, it was incredibly enthusiastic. "I'll commit these changes for you!"
- **Weird review/commit bugs**: I was probably using it wrong, but often even if I clicked Review and accepted changes and even if they were committed, it seemed to think they were still open files.
- **Sonnet 4.5 integration**: Cursor seemed well-optimized for this model. I didn't notice from the scroll of its "thoughts" that it had to back track much. When I tried Gemini 3 Pro Preview, it occasionally got stuck in a loop or its "thoughts" suggested it had to back track or go another way.
- **CSS best practices**: The models didn't initially prioritize mobile-first design and sometimes snuck in fixed pixel widths or used CSS that wasn't well aligned with Pico CSS's conventions despite prompting.

### Quote extraction task

One of the tasks in the notebook was to extract a decent quote from the normally paragraph-long review of a song from each source site. LLMs love to summarize or smooth over the grammar broken by the extraction, so this was a challenge.

I wanted to be very careful, here, so enforced strict substring matching, either of the full quote or pieces joined by " ... ". I also added a way for the model to report failure since some reviews just weren't appropriate (for example, talking about the artist but not the song).

Ultimately I made a first pass with Haiku and then fell back to Sonnet for cases that didn't work.

### Claude Code

More recently, I've gone back to Claude Code and doing the planning mode -> execute plan -> review routine. Doing this with Opus feels very solid but costly.

### Gemini Carbon Findings

Later on, I asked Gemini Carbon to audit the ranking math, notebook analyses, and JavaScript implementation. Reassuringly, conservative defaults (`0%` Provocation Boost, `3%` Consensus and Cluster Boosts) and the steep citation drop-off meant the default Top 25 was rock-solid (`25/25` overlap when simulated against an idealized engine). Still, the audit turned up great findings across the analysis, documentation, and tuning edge cases:

#### Mathematical & Analysis Takeaways

- **Circular "Peak Stability" Plot → Split-Half Calibration ([#112](https://github.com/eandx1/consensus-best-songs-2025/pull/112))**: My original stability script in the notebook compared Top-10 overlap across `K` and `P` against the production settings (`K = 20` and `P = 0.55`) themselves—which tautologically peaked at `100%` right at those defaults and made `P = 0.55` look like a discovered "peak of the stability curve." Replacing that with a non-circular 300-trial **split-half reliability** test (randomly splitting the 28 publications into disjoint halves of 14) vindicated both defaults for much better reasons: `K = 20` genuinely sits on an inverted-U out-of-sample reliability peak *and* is the exact integer cutoff excluding single-list songs from the Top 100, while `P = 0.55` sits at the "elbow" trading off passion picks against single-critic takeover rather than a stability peak.
- **Shadow Ranks & Jensen's Inequality — Math vs. Product Context ([#113](https://github.com/eandx1/consensus-best-songs-2025/pull/113))**: In a classic callback to *"Context changes are hard"* above, the fresh audit initially flagged midpoint Shadow Ranks (`(1 + N) / 2`) as underpaying unranked lists on convex decay curves (`score(midpoint) < average(scores)` by Jensen's inequality: ~4%–6% in Consensus mode, ~20%–27% in Conviction mode). Walking through the full product context flipped the conclusion: a single representative rank works cleanly across `Rank Cutoff`, `Cluster Threshold`, and user-tunable `👻` sliders—and in Conviction mode, publications that decline to stake a `#1` pick *should* carry less `#1`-obsession weight than ranked lists. We kept the design and documented the nuance.
- **Provocation Boost (`stdDev(ranks) / 100`) & Right-Censoring**: Measuring critic polarization via the standard deviation of *observed* ranks has three subtle side effects on variable-length Top-$N$ lists:
  1. *Right-censoring paradox*: A song ranked `#1` by two publications and omitted completely by the other 26 has `stdDev = 0` (`0%` boost), whereas if a third publication also likes it enough to include it at `#95`, `stdDev` jumps to `44.3`.
  2. *List-length asymmetry*: Because Consequence (`200` songs) is the only list extending past `#100`, all 10 of the highest-`stdDev` songs in `data.json` are tracks sitting in Consequence's `#138–#200` tail—including lukewarm pairs like `ELLE #24.5` + `Consequence #200` (*Dracula*, `stdDev = 87.8`).
  3. *Unranked tiers as variance*: Shadow ranks like `NPR Top 125` (`75.5`) register as rank disagreement even though that list is unranked. *(Disabled at `0%` by default; likely to be dropped or replaced with score-space dispersion in future editions.)*
- **Boundary Degeneration of `K` and `P` at `0`**: Allowing `k_value = 0` turns Consensus mode $(1 + 0) / (r + 0) = 1/r$ into a pure Zipf curve *steeper* than default Conviction mode ($1/r^{0.55}$), while allowing `p_exponent = 0.0` turns Conviction mode $1/r^0 = 1$ into flat unweighted citation counting where `#200` equals `#4`—inverting the philosophies of the two modes at their minimum slider bounds.

#### GitHub Issues Surfaced

- **[#104](https://github.com/eandx1/consensus-best-songs-2025/issues/104)** *(Fixed in [#111](https://github.com/eandx1/consensus-best-songs-2025/pull/111))*: Setting a source's weight to `0.00` zeroed its direct points, but muted sources still fed into Consensus Boost, Provocation Boost, Cluster Boost, tie-breaking, and left `0.0000`-score single-source songs in the list.
- **[#105](https://github.com/eandx1/consensus-best-songs-2025/issues/105)**: Fractional shadow ranks (`1.1–3.9`) trigger full `#1/#2/#3` podium bonuses via `Math.floor(rank)`, creating a sudden cliff between `3.9` and `4.0`.
- **[#106](https://github.com/eandx1/consensus-best-songs-2025/issues/106)**: Independent `Rank 1/2/3 Bonus` sliders allow `#2` or `#3` placements to outscore a `#1` placement from the same publication when `Rank 1 Bonus` is set lower than `Rank 2/3 Bonus`.
- **[#107](https://github.com/eandx1/consensus-best-songs-2025/issues/107)**: Dynamic helper text under the `K` and `P` sliders (and `AGENTS.md`) shows base decay ratios without noting that `Rank 1 Bonus` (`+10%` by default) increases `#1`'s effective weight.
- **[#108](https://github.com/eandx1/consensus-best-songs-2025/issues/108)**: `cluster_threshold` allows `min: 0`, acting as a hidden duplicate off-switch for Cluster Boost while conflicting with `rank_cutoff = 0` meaning `"Any"`.
- **[#109](https://github.com/eandx1/consensus-best-songs-2025/issues/109)**: `lnMaxListCount` is cached once at startup in `init()` from unfiltered list counts (predating `rank_cutoff`) rather than computed inside `RankingEngine.compute()`.
- **[#110](https://github.com/eandx1/consensus-best-songs-2025/issues/110)**: Sources excluded by `rank_cutoff` are marked `filtered: true` in `RankingEngine.compute()`, but `showStats()` doesn't use that flag yet to distinguish cut-off `+0.00` rows in the Ranking Details modal.

## 🤖 Claude Code Setup

If you're using [Claude Code](https://claude.ai/claude-code) for development, you can enable the Playwright MCP server to allow Claude to view, screenshot, and interact with the website during development.

### Setup

1. Add the Playwright MCP server:

   ```bash
   claude mcp add playwright npx '@playwright/mcp@latest'
   ```

2. Restart Claude Code to load the new configuration.

3. Start a local HTTP server in a separate terminal:
   ```bash
   python -m http.server 8000
   ```

This enables tools like `browser_navigate`, `browser_take_screenshot`, `browser_click`, and `browser_snapshot` for visual verification during development.

## 🧪 Testing

This project uses [Playwright](https://playwright.dev/python/) with `pytest` for end-to-end testing of the application. The test suite covers:

- **Core Rendering**: Verifies the song list, titles, and dynamic media links (YouTube, Spotify, etc.)
- **Interactive Logic**: Ensures user interactions like adjusting sliders update the URL state correctly
- **Modals**: Checks that detailed views (Reviews, Stats, About, Settings) render properly
- **Visual Regression**: Screenshot comparisons to catch unintended UI changes

### Running the Tests

```bash
cd python
uv sync        # Install dependencies (first time)
uv run pytest  # Run tests
```

Visual regression tests are automatically skipped when running locally (font rendering differs between macOS and Linux). CI runs all tests including visual regression.

### Visual Regression Tests

To run visual tests locally or update baselines, use the Docker script which matches the CI environment:

```bash
# Run ALL tests including visual regression (matches CI)
./scripts/test-docker.sh

# Update visual baselines after intentional UI changes
./scripts/test-docker.sh tests/test_theme_visual.py --update-snapshots
```

The Docker script uses Microsoft's official Playwright container (`mcr.microsoft.com/playwright:v1.57.0-noble`), the same image used in CI.

## 👤 Contact

You can find me over at [LinkedIn](https://www.linkedin.com/in/everett-anderson-swe/).

If you're curious about my personal favorites from 2025, they're roughly here: [Spotify](https://open.spotify.com/playlist/7yLu2nvMjkwFBohlnwoBgJ?si=2POb5gAkQPeirBSQ4xWHkQ) [YouTube Music](https://music.youtube.com/playlist?list=PLp1R3fJI8TQxEPql_ej08V3wW3A1ckG9A&si=gqQ88WLV2zEJp8xl)
