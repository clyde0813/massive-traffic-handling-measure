import json
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import sys
import warnings
import re

# matplotlib 경고 비활성화
warnings.filterwarnings("ignore", category=UserWarning)

# === 1. 폴더 경로 입력 ===
if len(sys.argv) < 2:
    print("사용법: python3 compare_k6_nodes_line.py <폴더경로>")
    print("예시:   python3 compare_k6_nodes_line.py ~/Documents/MTH/results")
    sys.exit(1)

base_dir = Path(sys.argv[1]).expanduser().resolve()
if not base_dir.exists():
    print(f"❌ 폴더를 찾을 수 없습니다: {base_dir}")
    sys.exit(1)

print(f"📂 대상 폴더: {base_dir}")

# === 2. JSON 파일 검색 및 정렬 ===
files = sorted(
    base_dir.glob("k3s_results_*.json"),
    key=lambda f: (int(re.search(r"node(\d+)", f.stem).group(1)),
                   int(re.search(r"target(\d+)", f.stem).group(1)))
)

if not files:
    print("⚠️  k3s_results_*.json 파일이 없습니다.")
    sys.exit(1)

print(f"🔍 {len(files)}개의 파일을 찾았습니다 (노드 및 타겟 순 정렬 완료).")

# === 3. 메트릭 추출 ===
records = []
for f in files:
    try:
        with open(f) as fp:
            data = json.load(fp)
            m = data["metrics"]
            node = int(re.search(r"node(\d+)", f.stem).group(1))
            target = int(re.search(r"target(\d+)", f.stem).group(1))

            records.append({
                "file": f.name,
                "node": node,
                "target": target,
                "avg_duration_ms": round(m["http_req_duration"]["avg"], 2),
                "p95_duration_ms": round(m["http_req_duration"]["p(95)"], 2),
                "req_rate": round(m["http_reqs"]["rate"], 2),
                "avg_ttfb_ms": round(m["http_req_waiting"]["avg"], 2),
                "fail_rate_%": round(
                    m["http_req_failed"]["passes"] / max(m["http_reqs"]["count"], 1) * 100, 3
                )
            })
    except Exception as e:
        print(f"⚠️ {f.name} 읽기 실패: {e}")

df = pd.DataFrame(records)
excel_path = base_dir / "k6_nodes_comparison.xlsx"
df.to_excel(excel_path, index=False)
print(f"✅ 결과 저장: {excel_path}")

# === 4. 그래프 함수 ===
plt.style.use("ggplot")

def plot_metric(metric, title, ylabel, colors, zoom_max=None):
    nodes = sorted(df["node"].unique())

    def plot_with_labels(sub, color, label):
        plt.plot(sub["target"], sub[metric],
                 marker="o", linewidth=2, color=color, label=label)

        # --- 모든 포인트에 라벨 표시 (겹침 완화용 오프셋) ---
        for j, (x, y) in enumerate(zip(sub["target"], sub[metric])):
            offset_x = 0
            offset_y = 12 if j % 2 == 0 else -18
            plt.text(x, y + offset_y, f"{y:.1f}",
                     ha="center", va="bottom",
                     fontsize=8, weight="bold",
                     color="black")

    # ---- 전체 그래프 (로그 스케일) ----
    plt.figure(figsize=(12, 6))
    for i, node in enumerate(nodes):
        sub = df[df["node"] == node].sort_values("target")
        plot_with_labels(sub, colors[i % len(colors)], f"Node {node}")

    plt.xscale("log")
    plt.xticks(sub["target"], labels=sub["target"])
    plt.title(title + " (Log Scale)", fontsize=14, pad=20)
    plt.ylabel(ylabel, fontsize=12)
    plt.xlabel("Target Users (Load)", fontsize=12)
    plt.legend(fontsize=10)
    plt.grid(True, linestyle=":", alpha=0.7)
    plt.tight_layout(pad=2.5)

    out_path = base_dir / f"{metric}_by_node_log.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"📈 {out_path.name} 생성 완료")

    # ---- 저부하 구간 확대 ----
    if zoom_max:
        plt.figure(figsize=(12, 6))
        for i, node in enumerate(nodes):
            sub = df[(df["node"] == node) & (df["target"] <= zoom_max)].sort_values("target")
            plot_with_labels(sub, colors[i % len(colors)], f"Node {node}")

        plt.title(f"{title} (Zoomed ≤ {zoom_max} users)", fontsize=14, pad=20)
        plt.ylabel(ylabel, fontsize=12)
        plt.xlabel("Target Users (Load)", fontsize=12)
        plt.legend(fontsize=10)
        plt.grid(True, linestyle=":", alpha=0.7)
        plt.tight_layout(pad=2.5)

        out_path_zoom = base_dir / f"{metric}_by_node_zoom.png"
        plt.savefig(out_path_zoom, dpi=300)
        plt.close()
        print(f"🔍 {out_path_zoom.name} 생성 완료")


# === 5. 그래프 생성 ===
print("\n--- 노드별 비교 그래프 생성 ---")
colors = ["steelblue", "darkorange", "forestgreen", "crimson", "purple", "gold"]

plot_metric("avg_duration_ms", "Average Request Duration by Node", "Time (ms)", colors, zoom_max=5000)
plot_metric("p95_duration_ms", "95th Percentile Duration by Node", "Time (ms)", colors, zoom_max=5000)
plot_metric("req_rate", "Request Rate by Node", "Requests/sec", colors, zoom_max=5000)
plot_metric("avg_ttfb_ms", "Average Time To First Byte (ms)", "Time (ms)", colors, zoom_max=5000)
plot_metric("fail_rate_%", "Failure Rate (%) by Node", "%", colors, zoom_max=5000)

print("\n🎯 완료: 노드별 로그 스케일 그래프 + 저부하 확대 그래프 + 엑셀 생성됨.")