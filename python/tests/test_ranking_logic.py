import re
from playwright.sync_api import Page, expect

def test_url_params_override_config(page: Page, server_url):
    """Test that URL parameters override default configuration."""
    # Default k_value is 20 in test_data.json
    # We pass k_value=50 in URL
    page.goto(f"{server_url}/?k_value=50")
    
    # Check via UI instead of internal state
    page.locator("#open-tune").click()
    
    # Check k_value slider
    k_slider = page.locator("#setting-ranking-k_value")
    expect(k_slider).to_have_value("50")

def test_slider_updates_url(page: Page, server_url):
    """Test that changing a slider updates the URL."""
    page.goto(server_url)
    
    # Open settings
    page.locator("#open-tune").click()
    
    # Find Consensus Boost slider (range input)
    # id="setting-ranking-consensus_boost"
    slider = page.locator("#setting-ranking-consensus_boost")
    expect(slider).to_be_visible()
    
    # Change value
    slider.fill("0.1") # 10%
    slider.dispatch_event("input")
    
    # Wait for debounce (250ms) + buffer
    page.wait_for_timeout(500)
    
    # Check URL
    expect(page).to_have_url(re.compile("consensus_boost=0.1"))
    
    # Verify the value persists in the UI
    expect(slider).to_have_value("0.1")

def test_consensus_mode_ranking_changes(page: Page, server_url):
    """Test that consensus mode settings changes produce ranking changes."""
    page.goto(server_url)
    page.wait_for_timeout(300)
    
    # Capture INITIAL state with default settings
    initial_top_song = page.locator(".song-card").first.locator("h3").inner_text()
    initial_song_2 = page.locator(".song-card").nth(1).locator("h3").inner_text()
    initial_song_3 = page.locator(".song-card").nth(2).locator("h3").inner_text()
    
    # Get initial scores for top song
    page.locator(".song-card").first.locator("header a[aria-label='View ranking details']").click()
    modal = page.locator("#modal-stats")
    expect(modal).to_be_visible()
    
    initial_norm_text = modal.locator("text=Normalized Score").locator("..").inner_text()
    initial_raw_text = modal.locator("text=Raw Score").locator("..").inner_text()
    initial_norm_score = float(re.search(r"(\d+\.\d+)", initial_norm_text).group(1))
    initial_raw_score = float(re.search(r"(\d+\.\d+)", initial_raw_text).group(1))
    
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    
    # Now CHANGE settings
    page.locator("#open-tune").click()
    page.wait_for_timeout(200)
    
    # Change settings:
    # - 5% consensus boost (0.05) [default is 3%]
    # - 0.0 Buzzfeed weight [default is 0.5]
    # - 0.0 Independent weight [default is 0.6]
    # - 15 K value [default is 20]
    
    # Set consensus boost to 5% (0.05)
    page.evaluate("document.getElementById('setting-ranking-consensus_boost').value = '0.05'")
    page.locator("#setting-ranking-consensus_boost").dispatch_event("input")
    
    # Set K value to 15
    page.evaluate("document.getElementById('setting-ranking-k_value').value = '15'")
    page.locator("#setting-ranking-k_value").dispatch_event("input")
    
    # Set Buzzfeed weight to 0.0
    page.evaluate("document.getElementById('setting-source_weight-Buzzfeed').value = '0'")
    page.locator("#setting-source_weight-Buzzfeed").dispatch_event("input")
    
    # Set Independent weight to 0.0
    page.evaluate("document.getElementById('setting-source_weight-Independent').value = '0'")
    page.locator("#setting-source_weight-Independent").dispatch_event("input")
    
    # Wait for debounce
    page.wait_for_timeout(500)
    
    # Check URL updated with expected settings
    expect(page).to_have_url(re.compile("consensus_boost=0.05"))
    expect(page).to_have_url(re.compile("k_value=15"))
    expect(page).to_have_url(re.compile("buzzfeed=0"))
    expect(page).to_have_url(re.compile("independent=0"))
    
    # Close settings modal
    page.locator("#modal-tune button", has_text="Close").click()
    page.wait_for_timeout(300)
    
    # Capture NEW state after settings change
    new_top_song = page.locator(".song-card").first.locator("h3").inner_text()
    new_song_2 = page.locator(".song-card").nth(1).locator("h3").inner_text()
    new_song_3 = page.locator(".song-card").nth(2).locator("h3").inner_text()
    
    # Verify song names to show ranking occurred (store for comparison)
    print(f"\nInitial rankings: #{1}={initial_top_song}, #{2}={initial_song_2}, #{3}={initial_song_3}")
    print(f"New rankings: #{1}={new_top_song}, #{2}={new_song_2}, #{3}={new_song_3}")
    
    # Get NEW scores for top song
    page.locator(".song-card").first.locator("header a[aria-label='View ranking details']").click()
    expect(modal).to_be_visible()
    
    # Check normalized score is 1.0 for top song (always true for #1)
    normalized_row = modal.locator("text=Normalized Score").locator("..")
    new_norm_text = normalized_row.inner_text()
    new_norm_score = float(re.search(r"(\d+\.\d+)", new_norm_text).group(1))
    assert new_norm_score == 1.0, f"Top song should have normalized score 1.0, got {new_norm_score}"
    
    # Extract raw score and verify it changed
    raw_row = modal.locator("text=Raw Score").locator("..")
    new_raw_text = raw_row.inner_text()
    new_raw_score = float(re.search(r"(\d+\.\d+)", new_raw_text).group(1))
    
    print(f"Initial scores: norm={initial_norm_score}, raw={initial_raw_score}")
    print(f"New scores: norm={new_norm_score}, raw={new_raw_score}")
    
    # The raw score should be different due to settings changes
    # (unless we're very unlucky with the math, which is unlikely given 5 different changes)
    assert abs(new_raw_score - initial_raw_score) > 0.001, \
        f"Raw score should have changed! Was {initial_raw_score}, still {new_raw_score}"
    
    # Check consensus boost contribution
    consensus_mul_row = modal.locator("text=Consensus Boost").locator("..")
    consensus_mul_text = consensus_mul_row.inner_text()
    consensus_boost_pct = float(re.search(r"(\d+\.\d+)%", consensus_mul_text).group(1))
    print(f"Consensus boost: {consensus_boost_pct}%")
    
    # With normalized consensus boost, the slider percentage represents the MAX boost
    # (for the song with the most lists). Songs with fewer lists get proportionally less.
    # A song on 10 lists with 5% boost slider will get: 5% * ln(10)/ln(max_list_count)
    # This should be positive and <= 5%
    assert consensus_boost_pct > 0, f"Expected consensus boost > 0%, got {consensus_boost_pct}%"
    assert consensus_boost_pct <= 5.1, f"Expected consensus boost <= 5%, got {consensus_boost_pct}%"
    
    # Check that Buzzfeed contribution is 0.0000
    buzzfeed_contrib = modal.locator(".contribution-row", has_text="Buzzfeed")
    if buzzfeed_contrib.count() > 0:
        expect(buzzfeed_contrib).to_contain_text("0.0000")
        print("✓ Buzzfeed weight=0 confirmed: contributes 0.0000")
    
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    
    # Check scores for songs #2, #3, and #25
    for idx, song_num in enumerate([1, 2, 24]):
        card = page.locator(".song-card").nth(song_num)
        card.locator("header a[aria-label='View ranking details']").click()
        expect(modal).to_be_visible()
        
        # Extract and verify scores exist and are reasonable
        norm_text = modal.locator("text=Normalized Score").locator("..").inner_text()
        raw_text = modal.locator("text=Raw Score").locator("..").inner_text()
        
        norm_score = float(re.search(r"(\d+\.\d+)", norm_text).group(1))
        raw_score = float(re.search(r"(\d+\.\d+)", raw_text).group(1))
        
        # Normalized scores should be descending (1.0 > song2 > song3 > ... > song25)
        assert 0 < norm_score <= 1.0, f"Song #{song_num+1} normalized score should be 0-1, got {norm_score}"
        assert raw_score > 0, f"Song #{song_num+1} raw score should be positive, got {raw_score}"
        
        print(f"Song #{song_num+1}: norm={norm_score:.4f}, raw={raw_score:.4f}")
        
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
    
    print("✓ All consensus mode ranking changes verified")

def test_conviction_mode_ranking_changes(page: Page, server_url):
    """Test that conviction mode settings changes produce ranking changes and different top songs."""
    page.goto(server_url)
    page.wait_for_timeout(300)
    
    # Capture INITIAL state with default consensus mode settings
    initial_top_song = page.locator(".song-card").first.locator("h3").inner_text()
    initial_song_2 = page.locator(".song-card").nth(1).locator("h3").inner_text()
    initial_song_3 = page.locator(".song-card").nth(2).locator("h3").inner_text()
    
    print(f"\nInitial (Consensus mode) rankings:")
    print(f"  #1: {initial_top_song}")
    print(f"  #2: {initial_song_2}")
    print(f"  #3: {initial_song_3}")
    
    # Get initial score for top song
    page.locator(".song-card").first.locator("header a[aria-label='View ranking details']").click()
    modal = page.locator("#modal-stats")
    expect(modal).to_be_visible()
    
    initial_raw_text = modal.locator("text=Raw Score").locator("..").inner_text()
    initial_raw_score = float(re.search(r"(\d+\.\d+)", initial_raw_text).group(1))
    print(f"  Initial top raw score: {initial_raw_score}")
    
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    
    # Now CHANGE to Conviction mode with different settings
    page.locator("#open-tune").click()
    page.wait_for_timeout(200)
    
    # Switch to Conviction mode (this will cause a significant ranking change)
    conviction_card = page.locator("article.mode-card", has_text="🔥 Conviction")
    conviction_card.click()
    page.wait_for_timeout(400)
    
    # Set P exponent to 0.7 (more aggressive decay, favors #1 ranks even more)
    page.evaluate("document.getElementById('setting-ranking-p_exponent').value = '0.7'")
    page.locator("#setting-ranking-p_exponent").dispatch_event("input")
    
    # Set consensus boost to 0% (removes advantage for appearing on many lists)
    page.evaluate("document.getElementById('setting-ranking-consensus_boost').value = '0'")
    page.locator("#setting-ranking-consensus_boost").dispatch_event("input")
    
    # Set cluster boost to 0% (removes crossover bonus)
    page.evaluate("document.getElementById('setting-ranking-cluster_boost').value = '0'")
    page.locator("#setting-ranking-cluster_boost").dispatch_event("input")
    
    # Set provocation boost to 5% (rewards polarizing songs)
    page.evaluate("document.getElementById('setting-ranking-provocation_boost').value = '0.05'")
    page.locator("#setting-ranking-provocation_boost").dispatch_event("input")
    
    # Wait for debounce
    page.wait_for_timeout(500)
    
    # Check URL updated
    expect(page).to_have_url(re.compile("decay_mode=conviction"))
    expect(page).to_have_url(re.compile("p_exponent=0.7"))
    expect(page).to_have_url(re.compile("consensus_boost=0"))
    expect(page).to_have_url(re.compile("cluster_boost=0"))
    expect(page).to_have_url(re.compile("provocation_boost=0.05"))
    
    # Close settings modal
    page.locator("#modal-tune button", has_text="Close").click()
    page.wait_for_timeout(300)
    
    # Capture NEW state after switching to Conviction mode
    new_top_song = page.locator(".song-card").first.locator("h3").inner_text()
    new_song_2 = page.locator(".song-card").nth(1).locator("h3").inner_text()
    new_song_3 = page.locator(".song-card").nth(2).locator("h3").inner_text()
    
    print(f"\nNew (Conviction mode) rankings:")
    print(f"  #1: {new_top_song}")
    print(f"  #2: {new_song_2}")
    print(f"  #3: {new_song_3}")
    
    # Verify that the ranking actually changed
    # (Conviction mode should produce different results than Consensus mode)
    ranking_changed = (
        new_top_song != initial_top_song or
        new_song_2 != initial_song_2 or
        new_song_3 != initial_song_3
    )
    assert ranking_changed, \
        "Rankings should change between Consensus and Conviction modes!"
    print("✓ Rankings changed between modes (as expected)")
    
    # Get NEW score for top song
    page.locator(".song-card").first.locator("header a[aria-label='View ranking details']").click()
    expect(modal).to_be_visible()
    
    new_norm_text = modal.locator("text=Normalized Score").locator("..").inner_text()
    new_raw_text = modal.locator("text=Raw Score").locator("..").inner_text()
    
    new_norm_score = float(re.search(r"(\d+\.\d+)", new_norm_text).group(1))
    new_raw_score = float(re.search(r"(\d+\.\d+)", new_raw_text).group(1))
    
    assert new_norm_score == 1.0, f"Top song should have normalized score 1.0, got {new_norm_score}"
    print(f"  New top raw score: {new_raw_score}")
    
    # Check that boosts are set correctly
    consensus_text = modal.locator("text=Consensus Boost").locator("..").inner_text()
    cluster_text = modal.locator("text=Cluster Boost").locator("..").inner_text()
    provocation_text = modal.locator("text=Provocation Boost").locator("..").inner_text()
    
    assert "0.00%" in consensus_text, f"Expected consensus boost 0.00%, got {consensus_text}"
    assert "0.00%" in cluster_text, f"Expected cluster boost 0.00%, got {cluster_text}"
    print("✓ Consensus and cluster boosts are 0.00% (as configured)")
    
    # Extract provocation boost - should be > 0% for songs with rank variation
    provocation_pct = float(re.search(r"(\d+\.\d+)%", provocation_text).group(1))
    print(f"  Provocation boost: {provocation_pct}%")
    
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    
    # Track the largest provocation boost and verify scores decrease
    max_provocation_boost = provocation_pct
    prev_norm_score = new_norm_score
    
    # Check scores for songs #2, #3, and #25
    for idx, song_num in enumerate([1, 2, 24]):
        card = page.locator(".song-card").nth(song_num)
        song_name = card.locator("h3").inner_text()
        card.locator("header a[aria-label='View ranking details']").click()
        expect(modal).to_be_visible()
        
        # Extract scores
        norm_text = modal.locator("text=Normalized Score").locator("..").inner_text()
        raw_text = modal.locator("text=Raw Score").locator("..").inner_text()
        consensus_text = modal.locator("text=Consensus Boost").locator("..").inner_text()
        cluster_text = modal.locator("text=Cluster Boost").locator("..").inner_text()
        provocation_text = modal.locator("text=Provocation Boost").locator("..").inner_text()
        
        norm_score = float(re.search(r"(\d+\.\d+)", norm_text).group(1))
        raw_score = float(re.search(r"(\d+\.\d+)", raw_text).group(1))
        
        # Verify scores are in valid range and descending
        assert 0 < norm_score < prev_norm_score, \
            f"Song #{song_num+1} norm score {norm_score} should be < previous {prev_norm_score}"
        assert raw_score > 0, f"Song #{song_num+1} raw score should be positive, got {raw_score}"
        
        # Verify boosts
        assert "0.00%" in consensus_text, f"Song #{song_num+1}: Expected consensus 0.00%"
        assert "0.00%" in cluster_text, f"Song #{song_num+1}: Expected cluster 0.00%"
        
        # Track max provocation boost
        prov_pct = float(re.search(r"(\d+\.\d+)%", provocation_text).group(1))
        max_provocation_boost = max(max_provocation_boost, prov_pct)
        
        print(f"  Song #{song_num+1} ({song_name}): norm={norm_score:.4f}, raw={raw_score:.4f}, provocation={prov_pct}%")
        
        prev_norm_score = norm_score
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
    
    # Verify we found at least one song with provocation boost > 0%
    assert max_provocation_boost > 0, \
        f"Expected max provocation boost > 0%, got {max_provocation_boost}%"
    print(f"✓ Max provocation boost found: {max_provocation_boost}%")
    print("✓ All conviction mode ranking changes verified")


def test_zero_weight_excludes_single_source_songs(page: Page, server_url):
    """Setting a source weight to 0 excludes songs cited only by that source."""
    page.goto(f"{server_url}/?n=100")
    page.wait_for_timeout(300)

    initial_count = page.locator(".song-card").count()
    expect(page.locator(".song-card", has_text="Anniversary")).to_have_count(1)

    # Set FADER weight to 0 ("It's Your Anniversary" only appears on FADER)
    page.goto(f"{server_url}/?w_fader=0&n=100")
    page.wait_for_timeout(300)

    expect(page.locator(".song-card", has_text="Anniversary")).to_have_count(0)
    assert page.locator(".song-card").count() == initial_count - 1

    # Tune modal counter should reflect reduced eligible song count
    page.locator("#open-tune").click()
    counter = page.locator("#eligible-songs-counter")
    expect(counter).to_have_text(f"Including {initial_count - 1} of {initial_count} songs")


def test_zero_weight_excluded_from_boosts_and_list_count(page: Page, server_url):
    """Zero-weight sources do not count toward List Count, Cluster Boost, or min_sources."""
    # Mute all Mainstream sources affecting RAYE ("WHERE IS MY HUSBAND!")
    page.goto(
        f"{server_url}/?w_buzzfeed=0&w_independent=0&w_billboard_staff=0&w_elle=0&w_variety=0&w_ap=0&w_ew=0&w_usa_today=0"
    )
    page.wait_for_timeout(300)

    raye_card = page.locator(".song-card", has_text="WHERE IS MY HUSBAND!")
    expect(raye_card).to_be_visible()
    raye_card.locator("header a[aria-label='View ranking details']").click()

    modal = page.locator("#modal-stats")
    expect(modal).to_be_visible()

    # RAYE had 10 lists with 3 clusters <= threshold 25 (6.00% cluster boost);
    # without the 4 Mainstream lists it has 6 lists across 2 qualifying clusters (3.00% cluster boost)
    list_count_text = modal.locator('tr:has-text("List Count") kbd').inner_text()
    assert int(list_count_text) == 6

    cluster_boost_text = modal.locator('tr:has-text("Cluster Boost") kbd').inner_text()
    assert cluster_boost_text == "3.00%"

    # Also verify min_sources counts only active (positive-weight) sources:
    # "2hollis - flash" is on Dazed, Complex, Pitchfork (3 lists). Muting Pitchfork leaves 2 active lists.
    page.goto(f"{server_url}/?w_pitchfork=0&min_sources=3&n=100")
    page.wait_for_timeout(300)
    expect(page.locator(".song-card", has_text="flash")).to_have_count(0)


def test_zero_weight_shows_filtered_note_in_playlist_exports(page: Page, server_url):
    """Playlist export modals show '(limited by your filters)' when 0-weight sources reduce song count."""
    # Disable Consequence (removes 6 single-source songs in test_data: 35 -> 29 songs)
    page.goto(f"{server_url}/?w_consequence=0")
    page.wait_for_timeout(300)

    # Check YouTube modal (default Top 50 > 29 available songs)
    page.locator("#hamburger-btn").click()
    page.locator("#open-youtube-menu").click()
    youtube_modal = page.locator("#modal-youtube")
    expect(youtube_modal).to_be_visible()
    expect(youtube_modal.locator("text=(limited by your filters)")).to_be_visible()
    youtube_modal.locator(".close-modal").first.click()

    # Check Download modal (both default Top 100 and 'All' button)
    page.locator("#hamburger-btn").click()
    page.locator("#open-download-menu").click()
    download_modal = page.locator("#modal-download")
    expect(download_modal).to_be_visible()
    expect(download_modal.locator("text=(limited by your filters)")).to_be_visible()

    download_modal.locator("button[data-action='dl-count']:has-text('All')").click()
    page.wait_for_timeout(200)
    expect(download_modal.locator("text=(limited by your filters)")).to_be_visible()


def test_all_zero_weights_shows_empty_state(page: Page, server_url, test_data):
    """Zeroing all source weights triggers the empty filter state and modal warnings."""
    zero_params = "&".join(
        f"w_{re.sub(r'[^a-z0-9]', '_', k.lower())}=0"
        for k in test_data["config"]["sources"].keys()
    )
    page.goto(f"{server_url}/?{zero_params}")
    page.wait_for_timeout(300)

    empty_state = page.locator(".empty-filter-state")
    expect(empty_state).to_be_visible()
    expect(empty_state).to_contain_text("No songs match your filters")
    expect(empty_state).to_contain_text("Disabled Sources:")


def test_fractional_shadow_ranks_do_not_get_podium_bonuses(page: Page, server_url):
    """Fractional shadow ranks (1.1-3.9) do not receive podium bonuses, while exact 1.0/2.0/3.0 do."""
    # "Townies" appears on NPR Top 25 (unranked, weight=1.0). With K=20 and rank3_bonus=1.2:
    # At shadow rank 3.9, contribution should be (1 + 20) / (3.9 + 20) = 0.8787 -> "+0.88"
    # (whereas Math.floor(3.9) === 3 would have given 0.8787 * 1.2 = 1.0544 -> "+1.05")
    page.goto(f"{server_url}/?npr_top_25=3.9&rank3_bonus=1.2&n=100")
    page.wait_for_timeout(300)

    townies_card = page.locator(".song-card", has_text="Townies")
    expect(townies_card).to_be_visible()
    townies_card.locator("header a[aria-label='View ranking details']").click()

    modal = page.locator("#modal-stats")
    expect(modal).to_be_visible()
    npr_kbd = modal.locator(
        'section:has-text("Source Contributions") tr:has-text("NPR Top 25") kbd'
    )
    expect(npr_kbd).to_have_text("+0.88")

    # Verify exact float behavior across 1.1-3.9 vs 1.0/2.0/3.0 via RankingEngine
    decay_checks = page.evaluate(
        """() => {
            const cfg = { decay_mode: 'consensus', k_value: 20, p_exponent: 0.55, rank1_bonus: 1.2, rank2_bonus: 1.15, rank3_bonus: 1.1 };
            return {
                r1_exact: window.RankingEngine.getDecayValue(1.0, cfg),
                r1_frac: window.RankingEngine.getDecayValue(1.1, cfg),
                r2_exact: window.RankingEngine.getDecayValue(2.0, cfg),
                r2_frac: window.RankingEngine.getDecayValue(2.5, cfg),
                r3_exact: window.RankingEngine.getDecayValue(3.0, cfg),
                r3_frac: window.RankingEngine.getDecayValue(3.9, cfg),
            };
        }"""
    )
    assert abs(decay_checks["r1_exact"] - (21 / 21) * 1.2) < 1e-9
    assert abs(decay_checks["r1_frac"] - (21 / 21.1)) < 1e-9
    assert abs(decay_checks["r2_exact"] - (21 / 22) * 1.15) < 1e-9
    assert abs(decay_checks["r2_frac"] - (21 / 22.5)) < 1e-9
    assert abs(decay_checks["r3_exact"] - (21 / 23) * 1.1) < 1e-9
    assert abs(decay_checks["r3_frac"] - (21 / 23.9)) < 1e-9

    # At exact shadow rank 3.0, UI contribution should receive rank3_bonus: (21 / 23) * 1.2 = 1.0957 -> "+1.10"
    page.goto(f"{server_url}/?npr_top_25=3.0&rank3_bonus=1.2&n=100")
    page.wait_for_timeout(300)

    townies_card = page.locator(".song-card", has_text="Townies")
    townies_card.locator("header a[aria-label='View ranking details']").click()
    expect(modal).to_be_visible()
    npr_kbd_exact = modal.locator(
        'section:has-text("Source Contributions") tr:has-text("NPR Top 25") kbd'
    )
    expect(npr_kbd_exact).to_have_text("+1.10")

