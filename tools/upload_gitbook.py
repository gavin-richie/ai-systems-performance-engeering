#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
upload_gitbook.py - 发布《AI Systems Performance Engineering》中英对照到 GitBook。

图片引用改写为 GitHub raw 绝对地址（仓库为 public，GitBook 可直接抓取）。
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(BASE, "docs")
TOKEN = os.environ.get("GITBOOK_TOKEN", "")
SPACE = os.environ.get("GITBOOK_SPACE", "GeeEDSqjIU2u0LNM038U")
API = "https://api.gitbook.com/v1"

RAW_BASE = "https://raw.githubusercontent.com/gavin-richie/ai-systems-performance-engeering/main/docs"

CHAPTERS = [
    ("readme", "关于本书"),
    ("ch01", "第1章 引言与AI系统概述 (Introduction and AI System Overview)"),
    ("ch02", "第2章 AI系统硬件概述 (AI Systems Hardware Overview)"),
    ("ch03", "第3章 GPU环境的OS、Docker与Kubernetes调优 (Tuning GPU OS, Docker, and Kubernetes)"),
    ("ch04", "第4章 分布式网络通信调优 (Distributed Network Communication Tuning)"),
    ("ch05", "第5章 GPU存储I/O优化 (GPU Storage I/O Optimization)"),
    ("ch06", "第6章 GPU架构、CUDA编程与最大化占用率 (GPU Architecture, CUDA Programming, and Maximizing Occupancy)"),
    ("ch07", "第7章 GPU内存访问模式分析与调优 (Analyzing and Tuning GPU Memory Access Patterns)"),
    ("ch08", "第8章 占用率调优、Warp效率与指令级并行 (Occupancy Tuning, Warp Efficiency, and Instruction-Level Parallelism)"),
    ("ch09", "第9章 提高CUDA内核效率与算术强度 (Improving CUDA Kernel Efficiency and Arithmetic Intensity)"),
    ("ch10", "第10章 内核内流水线、Warp特化与协作线程块集群 (Intra-Kernel Pipelining, Warp Specialization, and Cooperative Thread Block Clusters)"),
    ("ch11", "第11章 内核间流水线、同步与CUDA流有序内存分配 (Inter-Kernel Pipelining, Synchronization, and CUDA Stream-Ordered Memory Allocation)"),
    ("ch12", "第12章 动态调度、CUDA图与设备发起的内核编排 (Dynamic Scheduling, CUDA Graphs, and Device-Initiated Kernel Orchestration)"),
    ("ch13", "第13章 PyTorch性能分析、调优与扩展 (PyTorch Performance Profiling, Tuning, and Scaling)"),
    ("ch14", "第14章 PyTorch编译器、OpenAI Triton与XLA后端 (PyTorch Compiler, OpenAI Triton, and XLA Backends)"),
    ("ch15", "第15章 多节点推理、并行、解码与路由优化 (Multi-Node Inference, Parallelism, Decoding, and Routing Optimizations)"),
    ("ch16", "第16章 大规模推理的性能分析、调试与调优 (Profiling, Debugging, and Tuning Large-Scale Inference)"),
    ("ch17", "第17章 扩展分离式预填充与解码推理 (Scaling Disaggregated Prefill and Decode Inference)"),
    ("ch18", "第18章 高级预填充-解码与KV缓存调优 (Advanced Prefill-Decode and KV Cache Tuning)"),
    ("ch19", "第19章 动态自适应推理引擎优化 (Dynamic Adaptive Inference Engine Optimizations)"),
    ("ch20", "第20章 AI辅助性能优化与向百万GPU集群扩展 (AI-Assisted Performance Optimization and Scaling to Million GPU Clusters)"),
    ("appendix", "附录 (Appendix)"),
]

README_MD = """# 关于本书

**AI Systems Performance Engineering（中英对照）**
> 原著：Chris Fregly（O'Reilly Media）· 翻译：notlate-cn 社区 · 本站为 PhilCuriosity 维护副本

本书深入探讨 AI 系统性能工程的各个方面：从硬件架构到软件优化，从分布式训练到推理效率。
通过 DeepSeek 等实际案例，展示如何在资源受限的情况下榨取系统的最大性能。

- **📖 在线阅读（原站）**：https://gavin-richie.github.io/ai-systems-performance-engeering/
- **💻 源仓库**：https://github.com/gavin-richie/ai-systems-performance-engeering

## 目录

| 章节 | 标题 |
| --- | --- |
| [第1章](/pages/ch01) | 引言与AI系统概述 |
| [第2章](/pages/ch02) | AI系统硬件概述 |
| [第3章](/pages/ch03) | GPU环境的OS、Docker与Kubernetes调优 |
| [第4章](/pages/ch04) | 分布式网络通信调优 |
| [第5章](/pages/ch05) | GPU存储I/O优化 |
| [第6章](/pages/ch06) | GPU架构、CUDA编程与最大化占用率 |
| [第7章](/pages/ch07) | GPU内存访问模式分析与调优 |
| [第8章](/pages/ch08) | 占用率调优、Warp效率与指令级并行 |
| [第9章](/pages/ch09) | 提高CUDA内核效率与算术强度 |
| [第10章](/pages/ch10) | 内核内流水线、Warp特化与协作线程块集群 |
| [第11章](/pages/ch11) | 内核间流水线、同步与CUDA流有序内存分配 |
| [第12章](/pages/ch12) | 动态调度、CUDA图与设备发起的内核编排 |
| [第13章](/pages/ch13) | PyTorch性能分析、调优与扩展 |
| [第14章](/pages/ch14) | PyTorch编译器、OpenAI Triton与XLA后端 |
| [第15章](/pages/ch15) | 多节点推理、并行、解码与路由优化 |
| [第16章](/pages/ch16) | 大规模推理的性能分析、调试与调优 |
| [第17章](/pages/ch17) | 扩展分离式预填充与解码推理 |
| [第18章](/pages/ch18) | 高级预填充-解码与KV缓存调优 |
| [第19章](/pages/ch19) | 动态自适应推理引擎优化 |
| [第20章](/pages/ch20) | AI辅助性能优化与向百万GPU集群扩展 |
| [附录](/pages/appendix) | 附录 |

> 本 GitBook 版正文与插图与原站一致，采用中英对照排版。
"""


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def api(method, path, body=None):
    url = f"{API}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            raw = r.read().decode("utf-8")
            return r.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        log(f"! HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:400]}")
        raise


def convert(slug):
    """读取章节 md，改写图片引用为 raw 绝对地址。"""
    if slug == "readme":
        return README_MD
    fn = os.path.join(DOCS, "appendix", "appendix.md") if slug == "appendix" \
        else os.path.join(DOCS, "chapters", f"{slug}.md")
    s = open(fn, encoding="utf-8").read()

    def repl(m):
        rel = m.group(1).lstrip("./")
        return f"({RAW_BASE}/{rel})"

    s = re.sub(r"\((\.{1,2}/[\w\-./]+\.(?:png|jpe?g|gif|svg|webp))\)", repl, s, flags=re.I)
    return s


def main():
    if not TOKEN:
        raise SystemExit("缺少 GITBOOK_TOKEN")

    log(f"创建变更请求（space={SPACE}）")
    st, cr = api("POST", f"/spaces/{SPACE}/change-requests",
                 {"subject": "发布 AI Systems Performance Engineering 中英对照"})
    cr_id = cr.get("id") or cr.get("number")
    log(f"变更请求: {cr_id}")

    st, pages = api("GET", f"/spaces/{SPACE}/change-requests/{cr_id}/content/pages")
    items = pages.get("pages", pages.get("items", []))
    by_slug = {p.get("slug"): p for p in items}
    deletes = [{"operation": "delete_page", "page": p["id"]} for p in items
               if (p.get("title") or "").strip() in ("", "Untitled", "Page")
               and (p.get("slug") or "") in ("", "untitled", "page")]
    if deletes:
        api("POST", f"/spaces/{SPACE}/change-requests/{cr_id}/content",
            {"changes": deletes})
        log(f"已删除 {len(deletes)} 个空白默认页")

    batch = []
    created = updated = 0

    def flush():
        nonlocal batch
        if not batch:
            return
        api("POST", f"/spaces/{SPACE}/change-requests/{cr_id}/content",
            {"changes": batch})
        log(f"  ✓ 已提交 {len(batch)} 页")
        batch = []

    for slug, title in CHAPTERS:
        md = convert(slug)
        existing = by_slug.get(slug)
        if existing:
            batch.append({"operation": "update_page", "page": existing["id"],
                          "title": title, "document": {"markdown": md}})
            updated += 1
        else:
            batch.append({"operation": "insert_page", "title": title,
                          "slug": slug, "document": {"markdown": md}})
            created += 1
        # 大文件（>100KB）单独成批
        if len(md) > 100_000 or len(batch) >= 3:
            flush()
    flush()
    log(f"共处理 {created + updated} 页（新建 {created}，更新 {updated}）")

    log("合并变更请求")
    api("POST", f"/spaces/{SPACE}/change-requests/{cr_id}/merge")
    log("[+] 已发布")


if __name__ == "__main__":
    main()
