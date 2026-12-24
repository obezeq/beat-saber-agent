"""Per-difficulty rules. ms values are tempo independent; comments give the reason, human medians in docs/corpus-notes.md."""
R0 = [(x, 0) for x in range(4)]; OUT1 = [(0, 1), (3, 1)]; R2 = [(x, 2) for x in range(4)]
BASE = dict(w_model=1.0, w_roll=0.5, w_speed=0.5, w_motif=9.0, w_pitch=0.35, w_handpref=0.8, temp=0.6, beta=0.35, w_diag=0.8, w_inward=0.12, w_side=0.0, w_down=0.6, w_dbl=5.0,
            beam=80, topk=60, w_pose=2.2, w_skip=5.0, w_load=3.0, ks=12, kd=8, cell_cost={}, rep_free=2, top_down=True, same_hand=6.0, same_flat=0.6, cross_cost=2.5, pair_ms=700, reset_ms=4000, must_reset_ms=4000, reset_cost=3.0, max_roll_pos=45, w_horiz=0.0,
            use_pitch=True, pen16=0.5, dbl_grid=2, w_rep=0.85, w_met=1.0, backbeat=0.0, no_drum=0.0, w_off=0.0, multi_ratio=0, multi_gap_ms=9e9, chain_gap_ms=350, arcs=True, walls=True)
DIFFS = {
 # Easy, for an absolute beginner: one steady pulse (claps when the band plays), up/down, no crossed arms, no walls
 'Easy': dict(BASE, label='Easy', rank=1, dirs=[0, 1, 3], cells=R0 + OUT1, min_lane=1, max_roll=90, droll_fast=0, droll_slow=90, fast_ms=700,
      min_same_ms=700, reset_ms=2300, must_reset_ms=700, reset_cost=2.2, w_dbl=8.0, max_speed=4.0, cross=False, opp_parity=None, same_ok_ms=2400, grid=4, min_gap_ms=700, dbl_gap_ms=700, dbl_grid=4,
      double_ratio=0.22, max_gap=4, w_diag=0.0, w_side=1.3, w_down=2.0, pair_ms=1700, walls=False, rep_free=3, top_down=False, use_pitch=False, w_met=2.0, backbeat=0.5, no_drum=0.9, same_nps=True, phase_lock=True),
 # Normal: on the beat, claps never skipped, first diagonals
 'Normal': dict(BASE, label='Normal', rank=3, dirs=[0, 1, 2, 3, 6, 7, 4, 5], cells=R0 + OUT1 + R2, min_lane=1, max_roll=90, droll_fast=45, droll_slow=90, fast_ms=1000,
      min_same_ms=590, reset_ms=2300, must_reset_ms=1050, w_horiz=1.2, w_dbl=7.0, max_speed=6.0, cross=False, opp_parity=8.0, same_ok_ms=1500, grid=2, min_gap_ms=350, dbl_gap_ms=700, dbl_grid=4,
      double_ratio=0.28, max_gap=3, w_diag=0.5, w_down=2.0, pair_ms=1700, top_down=False, cell_cost={(1, 2): 1.0, (2, 2): 0.6, (3, 2): 0.6}, backbeat=0.35, no_drum=0.6, w_off=0.08, same_nps=True),
 # Hard: 1/2 beats, doubles on the backbeat, wall sways
 'Hard': dict(BASE, label='Hard', rank=5, dirs=list(range(8)), cells=R0 + OUT1 + R2, min_lane=1, max_roll=90, droll_fast=45, droll_slow=90, fast_ms=600,
      min_same_ms=355, max_speed=9.0, cross=False, opp_parity=3.0, same_ok_ms=760, grid=2, min_gap_ms=180, dbl_gap_ms=360, double_ratio=0.24, max_gap=2.5, w_down=1.5, pair_ms=1700, backbeat=0.2),
 # Expert: hands may swing every 1/2 beat around accents, stacks on the drops
 'Expert': dict(BASE, label='Expert', rank=7, dirs=list(range(8)), cells=R0 + OUT1 + R2, min_lane=0, max_roll=90, droll_fast=45, droll_slow=90, fast_ms=380,
      min_same_ms=178, max_speed=16.0, cross=True, opp_parity=1.8, same_ok_ms=560, same_hand=9.0, grid=1, min_gap_ms=85, dbl_gap_ms=178, double_ratio=0.19, multi_ratio=0.03, multi_gap_ms=300, max_gap=2, pen16=0.9,
      cell_cost={(1, 0): -0.5}, chains=('fill', 'turn')),
 # Expert+: full rhythm, bursts, stacks in the choruses, low-cross / high-open flow
 'ExpertPlus': dict(BASE, label='Expert+', rank=9, dirs=list(range(8)), cells=R0 + OUT1 + R2, min_lane=0, max_roll=90, droll_fast=60, droll_slow=90, fast_ms=300, max_roll_pos=90,
      min_same_ms=178, max_speed=19.0, cross=True, opp_parity=1.5, same_ok_ms=400, grid=1, min_gap_ms=85, dbl_gap_ms=178, double_ratio=0.34, multi_ratio=0.07, multi_gap_ms=178, max_gap=1.5, pen16=0.45,
      cell_cost={(1, 0): -0.6, (1, 2): -0.6}, chains=('turn',)),
}
