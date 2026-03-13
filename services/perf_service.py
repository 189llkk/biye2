# src/services/perf_service.py
"""
性能测试服务模块
"""
import asyncio
import time
import statistics
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
from datetime import datetime
from pathlib import Path

from src.core.search_engine import SearchEngine, SearchResult
from src.utils.serializers import serialize


class PerformanceService:
    """性能测试服务"""

    def __init__(self, engine: SearchEngine):
        self.engine = engine

        # 延迟获取 logger
        from src.utils.logging import get_logger
        self.logger = get_logger()

        self._performance_history = []
        self._max_history_size = 50

    async def run_single_search_test(
            self,
            test_queries: List[str],
            topk: int = 5,
            confidence_threshold: Optional[float] = None,
            iterations: int = 3
    ) -> Dict[str, Any]:
        """运行单条检索性能测试"""
        if not self.engine.is_ready:
            return {"error": "引擎未初始化"}

        try:
            results = {
                "test_type": "single_search",
                "test_queries": test_queries,
                "iterations": iterations,
                "topk": topk,
                "timestamp": datetime.now().isoformat()
            }

            latencies = []
            all_results = []

            for _ in range(iterations):
                iteration_latencies = []

                for query in test_queries:
                    start_time = time.perf_counter()

                    try:
                        search_results = self.engine.search(
                            query=query,
                            topk=topk,
                            confidence_threshold=confidence_threshold
                        )
                        end_time = time.perf_counter()
                        latency = (end_time - start_time) * 1000

                        iteration_latencies.append(latency)
                        all_results.append({
                            "query": query,
                            "latency": latency,
                            "results": len(search_results)
                        })

                    except Exception as e:
                        self.logger.warning(f"查询失败: {query}, 错误: {e}")
                        iteration_latencies.append(None)

                if iteration_latencies:
                    valid_latencies = [l for l in iteration_latencies if l is not None]
                    if valid_latencies:
                        latencies.append(valid_latencies)

            # 计算统计指标
            if latencies and all_results:
                flat_latencies = [item for sublist in latencies for item in sublist]
                flat_latencies = [l for l in flat_latencies if l is not None]

                if flat_latencies:
                    results.update({
                        "total_queries": len(test_queries) * iterations,
                        "avg_latency_ms": statistics.mean(flat_latencies),
                        "min_latency_ms": min(flat_latencies),
                        "max_latency_ms": max(flat_latencies),
                        "std_latency_ms": statistics.stdev(flat_latencies) if len(flat_latencies) > 1 else 0,
                        "p95_latency_ms": np.percentile(flat_latencies, 95),
                        "p99_latency_ms": np.percentile(flat_latencies, 99),
                        "throughput_qps": len(flat_latencies) / (sum(flat_latencies) / 1000) if sum(
                            flat_latencies) > 0 else 0,
                        "sample_results": all_results[:10]
                    })

            # 保存到历史
            self._add_to_history(results)

            return results

        except Exception as e:
            self.logger.error(f"单条检索性能测试失败: {e}")
            return {"error": f"性能测试失败: {str(e)}"}

    async def get_performance_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取性能测试历史记录"""
        return self._performance_history[-limit:] if self._performance_history else []

    def _add_to_history(self, result: Dict[str, Any]):
        """添加测试结果到历史"""
        if len(self._performance_history) >= self._max_history_size:
            self._performance_history.pop(0)
        self._performance_history.append(result)

    def cleanup(self):
        """清理资源"""
        self.logger.info("性能服务清理完成")