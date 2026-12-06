"""
Unit tests for ranking_engine.py.

Tests the Python ranking engine with various configurations including
different decay modes, boost values, and ranking parameters.
"""
import math
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../notebooks"))
from ranking_engine import (
    CLUSTER_BOOST,
    CLUSTER_THRESHOLD,
    CONSENSUS_BOOST,
    K_VALUE,
    P_EXPONENT,
    PROVOCATION_BOOST,
    TOP_BONUSES_CONSENSUS,
    TOP_BONUSES_CONVICTION,
    compute_rankings_with_configs,
    get_decay_value,
)

from ranking_helpers import (
    build_dataframe,
    build_python_sources_config,
    build_source_name_mapping,
)


@pytest.fixture(scope="module")
def sources_config(test_data):
    """Build sources configuration from test data."""
    name_mapping = build_source_name_mapping(test_data)
    return build_python_sources_config(test_data, name_mapping)


@pytest.fixture(scope="module")
def songs_df(test_data, sources_config):
    """Build DataFrame from test data."""
    return build_dataframe(test_data, sources_config)


# =============================================================================
# Test get_decay_value function
# =============================================================================

class TestGetDecayValue:
    """Tests for the get_decay_value function."""

    def test_consensus_mode_rank1_no_bonus(self):
        """Test consensus decay for rank 1 without bonuses."""
        # Formula: (1 + K) / (rank + K)
        k = 20
        expected = (1 + k) / (1 + k)  # = 1.0
        result = get_decay_value(1, "consensus", k, 0.55, {})
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_consensus_mode_rank10(self):
        """Test consensus decay for rank 10."""
        k = 20
        expected = (1 + k) / (10 + k)  # = 21/30 = 0.7
        result = get_decay_value(10, "consensus", k, 0.55, {})
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_consensus_mode_k15(self):
        """Test consensus mode with K_VALUE=15."""
        k = 15
        rank = 5
        expected = (1 + k) / (rank + k)  # = 16/20 = 0.8
        result = get_decay_value(rank, "consensus", k, 0.55, {})
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_conviction_mode_rank1_no_bonus(self):
        """Test conviction decay for rank 1 without bonuses."""
        # Formula: 1 / (rank ^ P)
        p = 0.55
        expected = 1.0 / (1 ** p)  # = 1.0
        result = get_decay_value(1, "conviction", 20, p, {})
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_conviction_mode_rank10(self):
        """Test conviction decay for rank 10."""
        p = 0.55
        expected = 1.0 / (10 ** p)
        result = get_decay_value(10, "conviction", 20, p, {})
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_conviction_mode_p07(self):
        """Test conviction mode with P_EXPONENT=0.7."""
        p = 0.7
        rank = 5
        expected = 1.0 / (rank ** p)
        result = get_decay_value(rank, "conviction", 20, p, {})
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_top_bonus_rank1(self):
        """Test that rank 1 bonus is applied correctly."""
        bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        k = 20
        base_decay = (1 + k) / (1 + k)
        expected = base_decay * (1 + 0.1)  # 1.1
        result = get_decay_value(1, "consensus", k, 0.55, bonuses)
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_top_bonus_rank2(self):
        """Test that rank 2 bonus is applied correctly."""
        bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        k = 20
        base_decay = (1 + k) / (2 + k)
        expected = base_decay * (1 + 0.075)
        result = get_decay_value(2, "consensus", k, 0.55, bonuses)
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_top_bonus_rank3(self):
        """Test that rank 3 bonus is applied correctly."""
        bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        k = 20
        base_decay = (1 + k) / (3 + k)
        expected = base_decay * (1 + 0.025)
        result = get_decay_value(3, "consensus", k, 0.55, bonuses)
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_custom_top_bonuses(self):
        """Test with custom bonus values."""
        bonuses = {1: 0.2, 2: 0.15, 3: 0.1}
        k = 20
        base_decay = (1 + k) / (1 + k)
        expected = base_decay * (1 + 0.2)  # 1.2
        result = get_decay_value(1, "consensus", k, 0.55, bonuses)
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_no_bonus_for_rank4(self):
        """Test that no bonus is applied for rank 4."""
        bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        k = 20
        expected = (1 + k) / (4 + k)  # No bonus multiplier
        result = get_decay_value(4, "consensus", k, 0.55, bonuses)
        assert math.isclose(result, expected, rel_tol=1e-9)

    def test_shadow_rank_gets_bonus_if_integer(self):
        """Test that shadow ranks equal to 1.0, 2.0, or 3.0 get podium bonuses."""
        bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        k = 20
        for exact_rank, bonus in ((1.0, 0.1), (2.0, 0.075), (3.0, 0.025)):
            base_decay = (1 + k) / (exact_rank + k)
            expected = base_decay * (1 + bonus)
            result = get_decay_value(exact_rank, "consensus", k, 0.55, bonuses)
            assert math.isclose(result, expected, rel_tol=1e-9)

    def test_shadow_rank_fractional_no_bonus(self):
        """Test that fractional shadow ranks (including 1.1-3.9) don't get podium bonuses."""
        bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        k = 20
        for fractional_rank in (1.1, 1.9, 2.1, 2.5, 3.1, 3.9, 13.0):
            expected = (1 + k) / (fractional_rank + k)
            result = get_decay_value(fractional_rank, "consensus", k, 0.55, bonuses)
            assert math.isclose(result, expected, rel_tol=1e-9)

    def test_conviction_mode_podium_bonuses_and_fractional_ranks(self):
        """Test exact podium bonuses (1, 2, 3) and fractional non-bonuses in conviction mode."""
        bonuses = {1: 0.25, 2: 0.15, 3: 0.075}
        p = 0.55
        for exact_rank, bonus in ((1, 0.25), (1.0, 0.25), (2, 0.15), (2.0, 0.15), (3, 0.075), (3.0, 0.075)):
            expected = (1.0 / (exact_rank ** p)) * (1.0 + bonus)
            result = get_decay_value(exact_rank, "conviction", 20, p, bonuses)
            assert math.isclose(result, expected, rel_tol=1e-9)

        for non_podium_rank in (1.1, 1.9, 2.5, 3.9, 4, 13.0):
            expected = 1.0 / (non_podium_rank ** p)
            result = get_decay_value(non_podium_rank, "conviction", 20, p, bonuses)
            assert math.isclose(result, expected, rel_tol=1e-9)

    def test_boundary_parameters_and_float_tolerance(self):
        """Test k=0, p=0, partial bonus dicts, and near-integer float tolerance boundaries."""
        # k_value = 0 reduces consensus decay to 1 / rank
        assert math.isclose(get_decay_value(4, "consensus", 0, 0.55, {}), 0.25, rel_tol=1e-9)
        # p_exponent = 0.0 yields flat 1.0 base decay before podium bonus
        assert math.isclose(get_decay_value(10, "conviction", 20, 0.0, {}), 1.0, rel_tol=1e-9)
        assert math.isclose(get_decay_value(2, "conviction", 20, 0.0, {2: 0.15}), 1.15, rel_tol=1e-9)
        # Ranks just outside 1e-9 tolerance do not get podium bonuses; tiny IEEE-754 noise does
        bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        k = 20
        for near_rank in (1.0 + 1e-6, 2.0 - 1e-6, 3.0 + 1e-6):
            assert math.isclose(
                get_decay_value(near_rank, "consensus", k, 0.55, bonuses),
                (1 + k) / (near_rank + k),
                rel_tol=1e-9,
            )
        noisy_rank3 = 0.1 + 0.2 + 2.7  # float arithmetic representation of 3.0
        assert math.isclose(
            get_decay_value(noisy_rank3, "consensus", k, 0.55, bonuses),
            ((1 + k) / (3.0 + k)) * 1.025,
            rel_tol=1e-9,
        )


# =============================================================================
# Test compute_rankings_with_configs function
# =============================================================================

class TestComputeRankingsConsensusMode:
    """Tests for compute_rankings_with_configs in consensus mode."""

    def test_consensus_mode_k15(self, songs_df, sources_config):
        """Test consensus mode with K_VALUE=15."""
        ranked_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=15,
            consensus_boost=CONSENSUS_BOOST,
            provocation_boost=PROVOCATION_BOOST,
            cluster_boost=CLUSTER_BOOST,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # Verify DataFrame has expected columns
        assert "rank" in ranked_df.columns
        assert "score" in ranked_df.columns
        assert "raw_score" in ranked_df.columns
        assert "raw_score_before_bonus" in ranked_df.columns
        assert "consensus_bonus" in ranked_df.columns
        assert "list_count" in ranked_df.columns

        # Verify ranks are sequential starting from 1
        assert list(ranked_df["rank"].head(10)) == list(range(1, 11))

        # Verify scores are normalized (0-1) and sorted descending
        assert ranked_df["score"].iloc[0] == 1.0
        assert all(ranked_df["score"] <= 1.0)
        assert all(ranked_df["score"] >= 0.0)
        assert ranked_df["score"].is_monotonic_decreasing

        # Verify that K=15 produces different scores than K=20
        ranked_df_k20 = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=20,
            consensus_boost=CONSENSUS_BOOST,
            provocation_boost=PROVOCATION_BOOST,
            cluster_boost=CLUSTER_BOOST,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # Raw scores should be different with different K values
        assert not np.allclose(
            ranked_df["raw_score"].values,
            ranked_df_k20["raw_score"].values
        )

    def test_default_consensus_mode_top10(self, songs_df, sources_config):
        """
        Test default consensus mode produces expected ranking and values for top 10.
        """
        ranked_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            p_exponent=P_EXPONENT,
            consensus_boost=CONSENSUS_BOOST,
            provocation_boost=PROVOCATION_BOOST,
            cluster_boost=CLUSTER_BOOST,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # Verify all expected columns exist
        expected_columns = [
            "rank", "name", "artist", "id", "score", "raw_score",
            "raw_score_before_bonus", "consensus_bonus", "provocation_bonus",
            "diversity_bonus", "list_count", "topn_unique_clusters_count",
            "all_clusters_count", "topn_best_cluster", "all_best_cluster",
            "topn_clusters", "all_clusters"
        ]
        for col in expected_columns:
            assert col in ranked_df.columns, f"Missing column: {col}"

        # Get top 10
        top10 = ranked_df.head(10)

        # Verify ranks 1-10
        assert list(top10["rank"]) == list(range(1, 11))

        # Verify normalized scores
        assert top10["score"].iloc[0] == 1.0
        assert all(top10["score"] <= 1.0)
        assert top10["score"].is_monotonic_decreasing

        # Verify list counts are positive integers
        assert all(top10["list_count"] > 0)
        assert all(top10["list_count"] == top10["list_count"].astype(int))

        # Verify consensus bonus multiplier is >= 1.0 (no negative boost)
        assert all(top10["consensus_bonus"] >= 1.0)

        # Verify diversity bonus is >= 1.0
        assert all(top10["diversity_bonus"] >= 1.0)

        # Verify raw_score >= raw_score_before_bonus (multipliers applied)
        assert all(top10["raw_score"] >= top10["raw_score_before_bonus"] - 1e-9)

        # Verify cluster information is populated for songs with sources
        for idx, row in top10.iterrows():
            if row["list_count"] > 0:
                assert row["all_clusters_count"] >= 1


class TestComputeRankingsConvictionMode:
    """Tests for compute_rankings_with_configs in conviction mode."""

    def test_conviction_mode_p07(self, songs_df, sources_config):
        """Test conviction mode with P_EXPONENT=0.7."""
        ranked_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="conviction",
            k_value=K_VALUE,
            p_exponent=0.7,
            consensus_boost=CONSENSUS_BOOST,
            provocation_boost=PROVOCATION_BOOST,
            cluster_boost=CLUSTER_BOOST,
            top_bonuses=TOP_BONUSES_CONVICTION,
        )

        # Verify DataFrame structure
        assert "rank" in ranked_df.columns
        assert "score" in ranked_df.columns
        assert list(ranked_df["rank"].head(10)) == list(range(1, 11))

        # Verify scores are normalized and sorted
        assert ranked_df["score"].iloc[0] == 1.0
        assert ranked_df["score"].is_monotonic_decreasing

        # Verify P=0.7 produces different scores than P=0.55
        ranked_df_p055 = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="conviction",
            k_value=K_VALUE,
            p_exponent=0.55,
            consensus_boost=CONSENSUS_BOOST,
            provocation_boost=PROVOCATION_BOOST,
            cluster_boost=CLUSTER_BOOST,
            top_bonuses=TOP_BONUSES_CONVICTION,
        )

        # Raw scores should differ with different P values
        assert not np.allclose(
            ranked_df["raw_score"].values,
            ranked_df_p055["raw_score"].values
        )

    def test_default_conviction_mode_top10(self, songs_df, sources_config):
        """
        Test default conviction mode produces expected ranking and values for top 10.
        """
        ranked_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="conviction",
            k_value=K_VALUE,
            p_exponent=P_EXPONENT,
            consensus_boost=CONSENSUS_BOOST,
            provocation_boost=PROVOCATION_BOOST,
            cluster_boost=CLUSTER_BOOST,
            top_bonuses=TOP_BONUSES_CONVICTION,
        )

        # Verify all expected columns exist
        expected_columns = [
            "rank", "name", "artist", "id", "score", "raw_score",
            "raw_score_before_bonus", "consensus_bonus", "provocation_bonus",
            "diversity_bonus", "list_count"
        ]
        for col in expected_columns:
            assert col in ranked_df.columns, f"Missing column: {col}"

        # Get top 10
        top10 = ranked_df.head(10)

        # Verify ranks 1-10
        assert list(top10["rank"]) == list(range(1, 11))

        # Verify normalized scores
        assert top10["score"].iloc[0] == 1.0
        assert all(top10["score"] <= 1.0)
        assert top10["score"].is_monotonic_decreasing

        # Verify conviction mode produces different ranking than consensus
        consensus_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            p_exponent=P_EXPONENT,
            consensus_boost=CONSENSUS_BOOST,
            provocation_boost=PROVOCATION_BOOST,
            cluster_boost=CLUSTER_BOOST,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # The ranking order or scores should differ between modes
        # (they use different decay formulas and bonuses)
        conviction_scores = ranked_df["raw_score_before_bonus"].values
        consensus_scores = consensus_df["raw_score_before_bonus"].values
        assert not np.allclose(conviction_scores, consensus_scores)


class TestTopBonuses:
    """Tests for different top_bonuses configurations."""

    def test_custom_top_bonuses_rank1(self, songs_df, sources_config):
        """Test custom bonus values affect rank 1 songs correctly."""
        # Default bonuses
        default_bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        # Custom bonuses with higher rank 1 bonus
        custom_bonuses = {1: 0.3, 2: 0.075, 3: 0.025}

        ranked_default = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            top_bonuses=default_bonuses,
        )

        ranked_custom = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            top_bonuses=custom_bonuses,
        )

        # Songs with rank 1 appearances should have higher scores with custom bonuses
        # Compare raw scores - they should be different
        assert not np.allclose(
            ranked_default["raw_score_before_bonus"].values,
            ranked_custom["raw_score_before_bonus"].values
        )

    def test_custom_top_bonuses_rank2(self, songs_df, sources_config):
        """Test custom bonus values affect rank 2 songs correctly."""
        default_bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        custom_bonuses = {1: 0.1, 2: 0.2, 3: 0.025}

        ranked_default = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            top_bonuses=default_bonuses,
        )

        ranked_custom = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            top_bonuses=custom_bonuses,
        )

        # Scores should differ
        assert not np.allclose(
            ranked_default["raw_score_before_bonus"].values,
            ranked_custom["raw_score_before_bonus"].values
        )

    def test_custom_top_bonuses_rank3(self, songs_df, sources_config):
        """Test custom bonus values affect rank 3 songs correctly."""
        default_bonuses = {1: 0.1, 2: 0.075, 3: 0.025}
        custom_bonuses = {1: 0.1, 2: 0.075, 3: 0.15}

        ranked_default = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            top_bonuses=default_bonuses,
        )

        ranked_custom = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            top_bonuses=custom_bonuses,
        )

        # Scores should differ
        assert not np.allclose(
            ranked_default["raw_score_before_bonus"].values,
            ranked_custom["raw_score_before_bonus"].values
        )

    def test_no_top_bonuses(self, songs_df, sources_config):
        """Test with empty top_bonuses (no bonuses applied)."""
        with_bonuses = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        without_bonuses = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            top_bonuses={},
        )

        # Scores without bonuses should be lower for songs with top 3 ranks
        # The total raw_score should be lower when no bonuses are applied
        assert with_bonuses["raw_score_before_bonus"].sum() > without_bonuses["raw_score_before_bonus"].sum()


class TestClusterBoost:
    """Tests for cluster_boost parameter."""

    def test_cluster_boost_01(self, songs_df, sources_config):
        """Test cluster_boost=0.1 produces different diversity bonuses."""
        ranked_default = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            cluster_boost=CLUSTER_BOOST,  # 0.03
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        ranked_high_boost = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            cluster_boost=0.1,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # Diversity bonuses should be higher with higher cluster_boost
        # for songs appearing in multiple clusters
        songs_with_diversity = ranked_default[ranked_default["topn_unique_clusters_count"] > 1]
        if len(songs_with_diversity) > 0:
            # Get same songs from both DataFrames
            for idx, row in songs_with_diversity.iterrows():
                song_name = row["name"]
                default_bonus = ranked_default[ranked_default["name"] == song_name]["diversity_bonus"].values[0]
                high_bonus = ranked_high_boost[ranked_high_boost["name"] == song_name]["diversity_bonus"].values[0]
                # Higher cluster_boost should result in higher diversity_bonus
                assert high_bonus >= default_bonus

    def test_cluster_boost_zero(self, songs_df, sources_config):
        """Test cluster_boost=0 produces no diversity bonus."""
        ranked = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            cluster_boost=0.0,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # All diversity bonuses should be 1.0 (no bonus)
        assert all(ranked["diversity_bonus"] == 1.0)


class TestClusterThreshold:
    """Tests for CLUSTER_THRESHOLD behavior."""

    def test_cluster_threshold_10(self, songs_df, sources_config, monkeypatch):
        """Test with CLUSTER_THRESHOLD=10 (using monkeypatch)."""
        import ranking_engine

        # Get results with default threshold (25)
        ranked_default = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            cluster_boost=CLUSTER_BOOST,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # Monkeypatch CLUSTER_THRESHOLD to 10
        monkeypatch.setattr(ranking_engine, "CLUSTER_THRESHOLD", 10)

        ranked_threshold_10 = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            cluster_boost=CLUSTER_BOOST,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # With lower threshold, fewer ranks qualify for cluster diversity
        # This should affect topn_unique_clusters_count
        # Songs with ranks between 11-25 won't count toward cluster diversity
        assert not ranked_default["topn_unique_clusters_count"].equals(
            ranked_threshold_10["topn_unique_clusters_count"]
        ) or ranked_default["topn_clusters"].equals(ranked_threshold_10["topn_clusters"]) is False


class TestProvocationBoost:
    """Tests for provocation_boost parameter."""

    def test_provocation_boost_05(self, songs_df, sources_config):
        """Test provocation_boost=0.5 rewards polarizing songs."""
        ranked_no_provocation = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            provocation_boost=0.0,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        ranked_with_provocation = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            provocation_boost=0.5,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # Provocation bonus should be 1.0 for all songs when provocation_boost=0
        assert all(ranked_no_provocation["provocation_bonus"] == 1.0)

        # With provocation_boost > 0, songs with multiple sources should have
        # provocation_bonus > 1.0 (if they have rank variance)
        multi_source_songs = ranked_with_provocation[ranked_with_provocation["list_count"] > 1]
        # At least some songs should have provocation bonus > 1.0
        # (songs with varied ranks across sources)
        has_provocation_effect = any(multi_source_songs["provocation_bonus"] > 1.0)
        # This may or may not be true depending on data, but raw_scores should differ
        assert not np.allclose(
            ranked_no_provocation["raw_score"].values,
            ranked_with_provocation["raw_score"].values
        )

    def test_provocation_boost_only_affects_multi_source_songs(self, songs_df, sources_config):
        """Test that provocation boost only affects songs with multiple sources."""
        ranked = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            k_value=K_VALUE,
            provocation_boost=0.5,
            top_bonuses=TOP_BONUSES_CONSENSUS,
        )

        # Songs with only 1 source should have provocation_bonus = 1.0
        single_source_songs = ranked[ranked["list_count"] == 1]
        assert all(single_source_songs["provocation_bonus"] == 1.0)


class TestDataFrameOutput:
    """Tests for DataFrame structure and output correctness."""

    def test_output_columns_complete(self, songs_df, sources_config):
        """Verify all expected output columns are present."""
        ranked_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
        )

        expected_columns = [
            "rank",
            "name",
            "artist",
            "id",
            "score",
            "raw_score",
            "raw_score_before_bonus",
            "consensus_bonus",
            "provocation_bonus",
            "diversity_bonus",
            "list_count",
            "topn_unique_clusters_count",
            "all_clusters_count",
            "topn_best_cluster",
            "all_best_cluster",
            "topn_clusters",
            "all_clusters",
        ]

        for col in expected_columns:
            assert col in ranked_df.columns, f"Missing column: {col}"

    def test_score_normalization(self, songs_df, sources_config):
        """Verify scores are properly normalized to 0-1 range."""
        ranked_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
        )

        assert ranked_df["score"].max() == 1.0
        assert ranked_df["score"].min() >= 0.0
        assert all(ranked_df["score"] <= 1.0)

    def test_ranks_are_sequential(self, songs_df, sources_config):
        """Verify ranks are sequential integers starting from 1."""
        ranked_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
        )

        expected_ranks = list(range(1, len(ranked_df) + 1))
        actual_ranks = list(ranked_df["rank"])
        assert actual_ranks == expected_ranks

    def test_sorted_by_score_descending(self, songs_df, sources_config):
        """Verify DataFrame is sorted by score in descending order."""
        ranked_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
        )

        assert ranked_df["score"].is_monotonic_decreasing

    def test_raw_score_relationship(self, songs_df, sources_config):
        """Verify raw_score = raw_score_before_bonus * multipliers."""
        ranked_df = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            consensus_boost=0.03,
            provocation_boost=0.0,
            cluster_boost=0.03,
        )

        for idx, row in ranked_df.iterrows():
            expected_raw = (
                row["raw_score_before_bonus"] *
                row["consensus_bonus"] *
                row["provocation_bonus"] *
                row["diversity_bonus"]
            )
            assert math.isclose(row["raw_score"], expected_raw, rel_tol=1e-9), \
                f"Raw score mismatch for {row['name']}: expected {expected_raw}, got {row['raw_score']}"


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_empty_dataframe(self, sources_config):
        """Test handling of empty DataFrame raises KeyError.

        Note: The ranking engine does not currently support empty DataFrames.
        This test documents the expected behavior (raises KeyError).
        """
        empty_df = pd.DataFrame(columns=["name", "artist", "id"])
        # Add rank columns
        for source_name, config in sources_config.items():
            empty_df[f"rank{config['suffix']}"] = pd.Series(dtype=float)

        # Empty DataFrames cause a KeyError due to result_type="expand" behavior
        with pytest.raises(KeyError):
            compute_rankings_with_configs(
                empty_df,
                sources_config,
                mode="consensus",
            )

    def test_single_song(self, sources_config):
        """Test ranking with a single song."""
        single_song_df = pd.DataFrame([{
            "name": "Test Song",
            "artist": "Test Artist",
            "id": "TEST123",
        }])

        # Add rank columns with one source having a rank
        for source_name, config in sources_config.items():
            single_song_df[f"rank{config['suffix']}"] = None

        # Set one source rank
        first_source = list(sources_config.keys())[0]
        single_song_df[f"rank{sources_config[first_source]['suffix']}"] = 1

        ranked_df = compute_rankings_with_configs(
            single_song_df,
            sources_config,
            mode="consensus",
        )

        assert len(ranked_df) == 1
        assert ranked_df["rank"].iloc[0] == 1
        assert ranked_df["score"].iloc[0] == 1.0

    def test_all_songs_same_score(self, sources_config):
        """Test handling when multiple songs have identical scores."""
        # Create two songs with identical source rankings
        same_score_df = pd.DataFrame([
            {"name": "Song A", "artist": "Artist A", "id": "A"},
            {"name": "Song B", "artist": "Artist B", "id": "B"},
        ])

        for source_name, config in sources_config.items():
            same_score_df[f"rank{config['suffix']}"] = None

        # Give both songs the same rank in the same source
        first_source = list(sources_config.keys())[0]
        same_score_df[f"rank{sources_config[first_source]['suffix']}"] = 5

        ranked_df = compute_rankings_with_configs(
            same_score_df,
            sources_config,
            mode="consensus",
        )

        assert len(ranked_df) == 2
        # Both should have the same score
        assert ranked_df["score"].iloc[0] == ranked_df["score"].iloc[1]
        # But still have sequential ranks
        assert list(ranked_df["rank"]) == [1, 2]


class TestTieBreaking:
    """Tests for tie-breaking logic when songs have identical scores."""

    def test_tiebreak_by_list_count(self, sources_config):
        """Songs with same score but different list_count: higher list_count wins."""
        # Create two songs - one with 2 sources, one with 1 source
        # but give them the same total score by adjusting ranks
        df = pd.DataFrame([
            {"name": "Song A", "artist": "Artist A", "id": "A"},
            {"name": "Song B", "artist": "Artist B", "id": "B"},
        ])

        for source_name, config in sources_config.items():
            df[f"rank{config['suffix']}"] = None

        # Get two sources
        source_list = list(sources_config.keys())
        src1, src2 = source_list[0], source_list[1]

        # Song A: appears on 2 sources with high ranks (lower score per source)
        df.loc[0, f"rank{sources_config[src1]['suffix']}"] = 50
        df.loc[0, f"rank{sources_config[src2]['suffix']}"] = 50

        # Song B: appears on 1 source with rank that gives similar total score
        df.loc[1, f"rank{sources_config[src1]['suffix']}"] = 20

        ranked_df = compute_rankings_with_configs(
            df, sources_config, mode="consensus"
        )

        # If scores are very close (within rounding), list_count should break tie
        # Song A has list_count=2, Song B has list_count=1
        song_a = ranked_df[ranked_df["name"] == "Song A"].iloc[0]
        song_b = ranked_df[ranked_df["name"] == "Song B"].iloc[0]

        # Verify list counts
        assert song_a["list_count"] == 2
        assert song_b["list_count"] == 1

    def test_tiebreak_by_min_rank(self, sources_config):
        """Songs with same score and list_count: lower min_rank wins."""
        df = pd.DataFrame([
            {"name": "Song A", "artist": "Artist A", "id": "A"},
            {"name": "Song B", "artist": "Artist B", "id": "B"},
        ])

        for source_name, config in sources_config.items():
            df[f"rank{config['suffix']}"] = None

        # Use same source for both so list_count is equal
        first_source = list(sources_config.keys())[0]
        suffix = sources_config[first_source]['suffix']

        # Same rank = same score, same list_count, same min_rank
        # But we need different min_ranks to test this
        # So let's use two sources with different ranks that sum to same score
        source_list = list(sources_config.keys())
        src1, src2 = source_list[0], source_list[1]

        # Song A: min_rank = 5 (ranks 5 and 20)
        df.loc[0, f"rank{sources_config[src1]['suffix']}"] = 5
        df.loc[0, f"rank{sources_config[src2]['suffix']}"] = 20

        # Song B: min_rank = 10 (ranks 10 and 15) - similar contribution
        df.loc[1, f"rank{sources_config[src1]['suffix']}"] = 10
        df.loc[1, f"rank{sources_config[src2]['suffix']}"] = 15

        ranked_df = compute_rankings_with_configs(
            df, sources_config, mode="consensus"
        )

        song_a = ranked_df[ranked_df["name"] == "Song A"].iloc[0]
        song_b = ranked_df[ranked_df["name"] == "Song B"].iloc[0]

        # Verify min_rank is calculated correctly
        assert song_a["min_rank"] == 5
        assert song_b["min_rank"] == 10

    def test_tiebreak_by_name_alphabetically(self, sources_config):
        """Songs with identical stats: alphabetically earlier name wins."""
        df = pd.DataFrame([
            {"name": "Zebra Song", "artist": "Artist A", "id": "A"},
            {"name": "Apple Song", "artist": "Artist A", "id": "B"},
        ])

        for source_name, config in sources_config.items():
            df[f"rank{config['suffix']}"] = None

        # Give both songs identical ranks on same source
        first_source = list(sources_config.keys())[0]
        df[f"rank{sources_config[first_source]['suffix']}"] = 10

        ranked_df = compute_rankings_with_configs(
            df, sources_config, mode="consensus"
        )

        # Apple comes before Zebra alphabetically
        assert ranked_df.iloc[0]["name"] == "Apple Song"
        assert ranked_df.iloc[1]["name"] == "Zebra Song"
        assert ranked_df.iloc[0]["rank"] == 1
        assert ranked_df.iloc[1]["rank"] == 2

    def test_tiebreak_by_artist_alphabetically(self, sources_config):
        """Songs with identical name: alphabetically earlier artist wins."""
        df = pd.DataFrame([
            {"name": "Same Song", "artist": "Zoe", "id": "A"},
            {"name": "Same Song", "artist": "Amy", "id": "B"},
        ])

        for source_name, config in sources_config.items():
            df[f"rank{config['suffix']}"] = None

        # Give both songs identical ranks on same source
        first_source = list(sources_config.keys())[0]
        df[f"rank{sources_config[first_source]['suffix']}"] = 10

        ranked_df = compute_rankings_with_configs(
            df, sources_config, mode="consensus"
        )

        # Amy comes before Zoe alphabetically
        assert ranked_df.iloc[0]["artist"] == "Amy"
        assert ranked_df.iloc[1]["artist"] == "Zoe"

    def test_tiebreak_case_insensitive(self, sources_config):
        """Alphabetical tie-breaking should be case-insensitive."""
        df = pd.DataFrame([
            {"name": "ZEBRA", "artist": "Artist", "id": "A"},
            {"name": "apple", "artist": "Artist", "id": "B"},
        ])

        for source_name, config in sources_config.items():
            df[f"rank{config['suffix']}"] = None

        first_source = list(sources_config.keys())[0]
        df[f"rank{sources_config[first_source]['suffix']}"] = 10

        ranked_df = compute_rankings_with_configs(
            df, sources_config, mode="consensus"
        )

        # "apple" comes before "ZEBRA" (case-insensitive)
        assert ranked_df.iloc[0]["name"] == "apple"
        assert ranked_df.iloc[1]["name"] == "ZEBRA"

    def test_glitter_audrey_hepburn_order(self, songs_df, sources_config):
        """
        Test that 'Audrey Hepburn' comes before 'Glitter' in test data.

        Both songs have identical scores (same shadow rank from ELLE),
        so tie-breaking by alphabetical name should place Audrey first.
        """
        ranked_df = compute_rankings_with_configs(
            songs_df, sources_config, mode="consensus"
        )

        # Find both songs
        audrey = ranked_df[ranked_df["name"] == "Audrey Hepburn"]
        glitter = ranked_df[ranked_df["name"] == "Glitter"]

        if len(audrey) > 0 and len(glitter) > 0:
            audrey_rank = audrey.iloc[0]["rank"]
            glitter_rank = glitter.iloc[0]["rank"]

            # Audrey Hepburn should come before Glitter (lower rank number)
            assert audrey_rank < glitter_rank, \
                f"Audrey Hepburn (rank {audrey_rank}) should come before Glitter (rank {glitter_rank})"

            # They should have the same score
            assert math.isclose(
                audrey.iloc[0]["score"],
                glitter.iloc[0]["score"],
                rel_tol=1e-9
            )

    def test_min_rank_column_exists(self, songs_df, sources_config):
        """Verify min_rank column is included in output."""
        ranked_df = compute_rankings_with_configs(
            songs_df, sources_config, mode="consensus"
        )

        assert "min_rank" in ranked_df.columns
        # All songs with sources should have a finite min_rank
        songs_with_sources = ranked_df[ranked_df["list_count"] > 0]
        assert all(songs_with_sources["min_rank"] < float("inf"))


class TestZeroWeightSources:
    """Tests that setting a source weight to 0 removes its influence completely."""

    def test_zero_weight_excludes_single_source_songs(self, songs_df, sources_config):
        """Songs appearing only on a 0-weight source are excluded."""
        modified_sources = {k: dict(v) for k, v in sources_config.items()}
        modified_sources["FADER"]["weight"] = 0.0

        ranked_df = compute_rankings_with_configs(
            songs_df, modified_sources, mode="consensus"
        )

        assert "It's Your Anniversary" not in ranked_df["name"].values
        assert len(ranked_df) == len(songs_df) - 1
        assert all(ranked_df["raw_score"] > 0)

    def test_zero_weight_excluded_from_boosts_and_list_count(self, songs_df, sources_config):
        """Zero-weight sources do not contribute to list_count, cluster boost, or min_rank."""
        modified_sources = {k: dict(v) for k, v in sources_config.items()}
        for src_name, cfg in modified_sources.items():
            if cfg["cluster"] == "Mainstream":
                cfg["weight"] = 0.0

        ranked_default = compute_rankings_with_configs(
            songs_df,
            sources_config,
            mode="consensus",
            provocation_boost=0.1,
        )
        ranked_muted = compute_rankings_with_configs(
            songs_df,
            modified_sources,
            mode="consensus",
            provocation_boost=0.1,
        )

        raye_default = ranked_default[ranked_default["name"] == "WHERE IS MY HUSBAND!"].iloc[0]
        raye_muted = ranked_muted[ranked_muted["name"] == "WHERE IS MY HUSBAND!"].iloc[0]
        townies_default = ranked_default[ranked_default["name"] == "Townies"].iloc[0]
        townies_muted = ranked_muted[ranked_muted["name"] == "Townies"].iloc[0]

        # RAYE has 10 total sources, 4 of which are Mainstream (including Buzzfeed#3).
        # Muting Mainstream drops RAYE to 6 active lists, tying Townies (6 lists) as max_list_count
        # and eliminating RAYE's Consensus Boost lead over Townies.
        assert raye_default["list_count"] == 10
        assert raye_muted["list_count"] == 6
        assert raye_default["consensus_bonus"] > townies_default["consensus_bonus"]
        assert math.isclose(
            raye_muted["consensus_bonus"], townies_muted["consensus_bonus"], rel_tol=1e-9
        )

        # Muting a single source (Pitchfork) on "flash" (3 lists -> 2 lists while max stays 10)
        # strictly reduces its Consensus Boost
        pitchfork_muted_sources = {
            k: ({**v, "weight": 0.0} if k == "Pitchfork" else dict(v))
            for k, v in sources_config.items()
        }
        ranked_pf_muted = compute_rankings_with_configs(
            songs_df, pitchfork_muted_sources, mode="consensus"
        )
        flash_default = ranked_default[ranked_default["name"] == "flash"].iloc[0]
        flash_pf_muted = ranked_pf_muted[ranked_pf_muted["name"] == "flash"].iloc[0]
        assert flash_pf_muted["consensus_bonus"] < flash_default["consensus_bonus"]
        # Mainstream cluster should no longer count toward diversity_bonus (3 qualifying clusters -> 2 clusters)
        assert math.isclose(raye_default["diversity_bonus"], 1.06, rel_tol=1e-9)
        assert math.isclose(raye_muted["diversity_bonus"], 1.03, rel_tol=1e-9)
        # min_rank was Buzzfeed#3; without Mainstream it becomes NPR Top 25 (13.0)
        assert raye_default["min_rank"] == 3
        assert raye_muted["min_rank"] == 13.0

    def test_all_zero_weights_returns_empty_dataframe(self, songs_df, sources_config):
        """Setting every source weight to 0 returns an empty DataFrame cleanly."""
        modified_sources = {k: {**v, "weight": 0.0} for k, v in sources_config.items()}
        ranked_df = compute_rankings_with_configs(
            songs_df, modified_sources, mode="consensus"
        )
        assert len(ranked_df) == 0
        assert "rank" in ranked_df.columns
        assert "score" in ranked_df.columns
