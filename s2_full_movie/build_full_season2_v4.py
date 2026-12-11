#!/usr/bin/env python3
"""
Season 2 Full Movie v4 Builder (Akharin Nafar)
- 100% sample-accurate single-pass audio filtergraph (zero keyframe overlap, zero duplicate words)
- Exact keyframe-snapped lossless video copy for untouched spans + frame-accurate re-encode for edited spans
- 100% real natural recorded SFX (Wikimedia Commons CC-BY / Public Domain):
  * Real human heartbeat (Heartbeat.ogg + Heartbeat speedsup.wav)
  * Real zombie horde (Zombie-Gutteral-Sounds.ogg + Monster growls.ogg + Zombie moan.ogg + Walking through snow.mp3)
"""
import os, sys, json, subprocess, math

SRC = '/tmp/v3_src.mp4'
OUT_DIR = '/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output'
OUT_1080 = os.path.join(OUT_DIR, 'S2-FULL-MOVIE-Zemestan-EP1-to-EP10-1080p-FINAL.mp4')
OUT_480 = os.path.join(OUT_DIR, 'S2-FULL-MOVIE-Zemestan-EP1-to-EP10-480p-PREVIEW.mp4')
WORK = '/tmp/v4_build'
os.makedirs(WORK, exist_ok=True)

SFX_ZOMBIES = '/tmp/real_sfx/sfx_zombies_real.wav'
SFX_HEARTBEAT = '/tmp/real_sfx/sfx_heartbeat_real.wav'

def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        print("CMD FAILED:", ' '.join(cmd))
        print(p.stderr[-2000:])
        sys.exit(1)
    return p.stdout

def get_duration(path):
    return float(run([
        'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'default=nw=1:nk=1', path
    ]).strip())

def get_keyframes_around(src, t_start, t_end):
    """Get exact video keyframe PTS in [t_start, t_end]."""
    out = run([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-read_intervals', f'{max(0, t_start)}%{t_end}',
        '-skip_frame', 'nokey',
        '-show_entries', 'frame=pts_time',
        '-of', 'csv=p=0', src
    ])
    kfs = []
    for line in out.strip().splitlines():
        line = line.strip().rstrip(',')
        if line:
            try:
                kfs.append(float(line))
            except ValueError:
                pass
    return sorted(set(kfs))

def make_onmodel_night_wheelbarrow_1080(out_path, dur=4.59):
    """Extract authentic on-model night wheelbarrow close-up from v3 at 481.0s and animate gentle zoom at 1080p30."""
    frame_jpg = os.path.join(WORK, 'onmodel_wb_1080.jpg')
    run(['ffmpeg', '-y', '-v', 'error', '-ss', '481.0', '-i', SRC, '-frames:v', '1', '-q:v', '2', frame_jpg])
    nframes = int(round(dur * 30))
    run([
        'ffmpeg', '-y', '-v', 'error',
        '-loop', '1', '-i', frame_jpg,
        '-vf', f"scale=2112:1188,zoompan=z='1.0+0.04*on/{nframes}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={nframes}:s=1920x1080:fps=30,format=yuv420p",
        '-t', f'{dur:.4f}',
        '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.0', '-pix_fmt', 'yuv420p',
        '-crf', '18', '-preset', 'fast', '-r', '30', '-video_track_timescale', '90000',
        '-an', out_path
    ])

def main():
    dur_src = get_duration(SRC)
    print(f"Source v3 duration: {dur_src:.3f}s")

    # 1. Build 1080p on-model night wheelbarrow replacement clip
    wb_clip = os.path.join(WORK, 'onmodel_wb_1080.mp4')
    make_onmodel_night_wheelbarrow_1080(wb_clip, dur=489.39 - 484.80)
    print("Built 1080p on-model night wheelbarrow clip.")

    # Define ALL chronological timeline segments covering [0, dur_src]
    # Each entry: (start, end, speed, mode, sfx_tag)
    # mode: 'normal' | 'replace_wb' | 'speedup'
    # Cuts are simply omitted between adjacent segments!
    # Cuts:
    #   [192.95, 196.05]
    #   [452.45, 460.85]
    #   [483.20, 484.80]
    #   [497.22, 498.13]
    #   [975.50, 980.30]
    timeline = [
        (0.00,    192.95,  1.00, 'normal',     None),
        (196.05,  452.45,  1.00, 'normal',     None),
        (460.85,  483.20,  1.00, 'normal',     None),
        (484.80,  489.39,  1.00, 'replace_wb', None),
        (489.39,  497.22,  1.00, 'normal',     None),
        (498.13,  514.00,  1.00, 'normal',     None),
        (514.00,  545.00,  1.14, 'speedup',    None),
        (545.00,  975.50,  1.00, 'normal',     None),
        (980.30,  1902.50, 1.00, 'normal',     None),
        (1902.50, 1922.00, 1.16, 'speedup',    None),
        (1922.00, 2114.00, 1.00, 'normal',     None),
        (2114.00, 2138.00, 1.00, 'normal',     'zombies_main'),
        (2138.00, 2204.00, 1.00, 'normal',     None),
        (2204.00, 2236.00, 1.15, 'speedup',    'zombies_sub'),
        (2236.00, 2622.00, 1.00, 'normal',     None),
        (2622.00, 2646.50, 1.14, 'speedup',    None),
        (2646.50, 2692.00, 1.00, 'normal',     None),
        (2692.00, 2716.00, 1.00, 'normal',     'heartbeat'),
        (2716.00, dur_src, 1.00, 'normal',     None),
    ]

    # ---------------------------------------------------------
    # STEP A: Single-pass sample-accurate AUDIO master (zero clicks, zero overlap!)
    # ---------------------------------------------------------
    print("Step A: Building single-pass sample-accurate master audio...")
    a_filters = []
    a_labels = []
    # Inputs: 0 = SRC, 1 = SFX_ZOMBIES, 2 = SFX_HEARTBEAT
    for idx, (s, e, spd, mode, sfx) in enumerate(timeline):
        lbl = f'a{idx}'
        chain = f'[0:a]atrim=start={s:.4f}:end={e:.4f},asetpts=PTS-STARTPTS'
        if spd != 1.0:
            chain += f',atempo={spd:.4f}'
        if sfx == 'zombies_main':
            out_dur = (e - s) / spd
            a_filters.append(f'{chain}[{lbl}_base]')
            a_filters.append(f'[1:a]atrim=0:{out_dur:.4f},asetpts=PTS-STARTPTS,volume=0.40[{lbl}_sfx]')
            a_filters.append(f'[{lbl}_base][{lbl}_sfx]amix=inputs=2:duration=first:normalize=0[{lbl}]')
        elif sfx == 'zombies_sub':
            out_dur = (e - s) / spd
            a_filters.append(f'{chain}[{lbl}_base]')
            a_filters.append(f'[1:a]atrim=0:{out_dur:.4f},asetpts=PTS-STARTPTS,volume=0.22[{lbl}_sfx]')
            a_filters.append(f'[{lbl}_base][{lbl}_sfx]amix=inputs=2:duration=first:normalize=0[{lbl}]')
        elif sfx == 'heartbeat':
            out_dur = (e - s) / spd
            a_filters.append(f'{chain}[{lbl}_base]')
            a_filters.append(f'[2:a]atrim=0:{out_dur:.4f},asetpts=PTS-STARTPTS,volume=0.55[{lbl}_sfx]')
            a_filters.append(f'[{lbl}_base][{lbl}_sfx]amix=inputs=2:duration=first:normalize=0[{lbl}]')
        else:
            a_filters.append(f'{chain}[{lbl}]')
        a_labels.append(f'[{lbl}]')

    a_filters.append(''.join(a_labels) + f'concat=n={len(a_labels)}:v=0:a=1[aout]')
    af_script = os.path.join(WORK, 'audio_filter.txt')
    with open(af_script, 'w') as f:
        f.write(';\n'.join(a_filters))

    master_aac = os.path.join(WORK, 'master_audio.m4a')
    run([
        'ffmpeg', '-y', '-v', 'error',
        '-i', SRC, '-i', SFX_ZOMBIES, '-i', SFX_HEARTBEAT,
        '-filter_complex_script', af_script,
        '-map', '[aout]', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
        master_aac
    ])
    audio_dur = get_duration(master_aac)
    expected_dur = sum((e - s) / spd for s, e, spd, _, _ in timeline)
    print(f"Master audio built: {audio_dur:.3f}s (expected {expected_dur:.3f}s, diff={audio_dur - expected_dur:+.3f}s)")

    # ---------------------------------------------------------
    # STEP B: Smart Video Assembly (lossless keyframe copy for long untouched spans,
    #         exact frame-accurate re-encode for short boundary/edited spans)
    # ---------------------------------------------------------
    # Merge adjacent 'normal' segments ONLY if their boundaries are contiguous (e.g. SFX-only segments)
    v_timeline = []
    for s, e, spd, mode, _ in timeline:
        if v_timeline and mode == 'normal' and v_timeline[-1][3] == 'normal' and abs(v_timeline[-1][1] - s) < 1e-4:
            ps, pe, pspd, pmode = v_timeline[-1]
            v_timeline[-1] = (ps, e, pspd, pmode)
        else:
            v_timeline.append((s, e, spd, mode))

    print(f"Step B: Building video across {len(v_timeline)} video segments...")
    ts_parts = []
    part_idx = 0

    def encode_video_span(s, e, spd, out_ts):
        """Frame-accurate re-encode of [s, e] at speed spd into MPEG-TS."""
        coarse = max(0.0, s - 4.0)
        rel_s = s - coarse
        rel_e = e - coarse
        vf = f'trim=start={rel_s:.6f}:end={rel_e:.6f},setpts=(PTS-STARTPTS)/{spd:.6f},fps=30,format=yuv420p'
        run([
            'ffmpeg', '-y', '-v', 'error',
            '-ss', f'{coarse:.6f}', '-i', SRC,
            '-vf', vf,
            '-an',
            '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.0', '-pix_fmt', 'yuv420p',
            '-crf', '19', '-preset', 'fast', '-r', '30', '-g', '60',
            '-f', 'mpegts', out_ts
        ])

    def copy_video_span(kf_start, kf_end, out_ts):
        """Lossless keyframe-to-keyframe copy into MPEG-TS."""
        dur = kf_end - kf_start
        # Subtract half a frame (0.016s) from -t so we stop strictly BEFORE kf_end (which starts next chunk)
        run([
            'ffmpeg', '-y', '-v', 'error',
            '-ss', f'{kf_start:.6f}', '-i', SRC,
            '-t', f'{dur - 0.016:.6f}',
            '-an', '-c:v', 'copy', '-bsf:v', 'h264_mp4toannexb',
            '-f', 'mpegts', out_ts
        ])

    for seg_i, (s, e, spd, mode) in enumerate(v_timeline):
        seg_dur = e - s
        if mode == 'replace_wb':
            out_ts = os.path.join(WORK, f'v_{part_idx:03d}.ts')
            run(['ffmpeg', '-y', '-v', 'error', '-i', wb_clip, '-an', '-c:v', 'copy', '-bsf:v', 'h264_mp4toannexb', '-f', 'mpegts', out_ts])
            ts_parts.append(out_ts)
            part_idx += 1
            print(f"  [seg {seg_i:02d}] REPLACE_WB {s:.2f}-{e:.2f} ({seg_dur:.2f}s)")
            continue

        if mode == 'speedup' or seg_dur < 25.0:
            out_ts = os.path.join(WORK, f'v_{part_idx:03d}.ts')
            encode_video_span(s, e, spd, out_ts)
            ts_parts.append(out_ts)
            part_idx += 1
            print(f"  [seg {seg_i:02d}] ENCODE ({mode} {spd}x) {s:.2f}-{e:.2f} -> {seg_dur/spd:.2f}s")
            continue

        # Long normal segment (>= 25s): find interior keyframes to copy losslessly!
        kfs_start = get_keyframes_around(SRC, s, s + 12.0)
        kfs_end = get_keyframes_around(SRC, e - 12.0, e)
        kf_a = next((k for k in kfs_start if k >= s + 0.05), None) if s > 0.01 else 0.0
        kf_b = max((k for k in kfs_end if k <= e - 0.05), default=None) if e < dur_src - 0.1 else dur_src

        if kf_a is not None and kf_b is not None and (kf_b - kf_a) > 12.0:
            # Lead-in [s, kf_a] (encode if > 0.02s)
            if kf_a - s > 0.02:
                out_ts = os.path.join(WORK, f'v_{part_idx:03d}.ts')
                encode_video_span(s, kf_a, 1.0, out_ts)
                ts_parts.append(out_ts)
                part_idx += 1
            # Middle [kf_a, kf_b] (LOSSLESS COPY!)
            out_ts = os.path.join(WORK, f'v_{part_idx:03d}.ts')
            if e >= dur_src - 0.1 and kf_b >= dur_src - 0.1:
                run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{kf_a:.6f}', '-i', SRC, '-an', '-c:v', 'copy', '-bsf:v', 'h264_mp4toannexb', '-f', 'mpegts', out_ts])
            else:
                copy_video_span(kf_a, kf_b, out_ts)
            ts_parts.append(out_ts)
            part_idx += 1
            # Tail [kf_b, e] (encode if > 0.02s and not EOF)
            if e < dur_src - 0.1 and (e - kf_b) > 0.02:
                out_ts = os.path.join(WORK, f'v_{part_idx:03d}.ts')
                encode_video_span(kf_b, e, 1.0, out_ts)
                ts_parts.append(out_ts)
                part_idx += 1
            print(f"  [seg {seg_i:02d}] HYBRID COPY {s:.2f} -> [kf {kf_a:.2f}..{kf_b:.2f} ({kf_b-kf_a:.1f}s lossless)] -> {e:.2f}")
        else:
            out_ts = os.path.join(WORK, f'v_{part_idx:03d}.ts')
            encode_video_span(s, e, 1.0, out_ts)
            ts_parts.append(out_ts)
            part_idx += 1
            print(f"  [seg {seg_i:02d}] ENCODE fallback {s:.2f}-{e:.2f}")

    # Concat all video TS parts + mux with single-pass master audio!
    concat_file = os.path.join(WORK, 'v_concat.txt')
    with open(concat_file, 'w') as f:
        for p in ts_parts:
            f.write(f"file '{p}'\n")

    print(f"Step C: Muxing {len(ts_parts)} video parts + master audio into 1080p MP4...")
    run([
        'ffmpeg', '-y', '-v', 'error',
        '-f', 'concat', '-safe', '0', '-i', concat_file,
        '-i', master_aac,
        '-map', '0:v:0', '-map', '1:a:0',
        '-c:v', 'copy', '-c:a', 'copy',
        '-movflags', '+faststart',
        OUT_1080
    ])

    v_dur = float(run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration', '-of', 'default=nw=1:nk=1', OUT_1080]).strip())
    a_dur = float(run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=duration', '-of', 'default=nw=1:nk=1', OUT_1080]).strip())
    sz_mb = os.path.getsize(OUT_1080) / (1024 * 1024)
    print(f"DONE 1080p! Size={sz_mb:.1f} MB | Video={v_dur:.3f}s | Audio={a_dur:.3f}s | Drift={abs(v_dur-a_dur):.3f}s")

if __name__ == '__main__':
    main()
