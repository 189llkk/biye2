# src/api/routers/visualization.py
from fastapi import APIRouter, Depends, Query

from ..dependencies import get_engine, require_ready_engine
from ..schemas import BaseResponse
from src.core.search_engine import SearchEngine
from src.utils.exceptions import convert_to_http_exception

router = APIRouter(prefix="/visualization", tags=["📊 可视化"])


@router.get(
    "/vectors",
    response_model=BaseResponse,
    summary="向量分布可视化"
)
async def vector_visualization(
        max_items: int = Query(default=200, ge=10, le=1000),
        dims: int = Query(default=2, ge=2, le=3),
        engine: SearchEngine = Depends(require_ready_engine)
):
    try:
        from sklearn.decomposition import PCA

        embeddings = engine.data_adapter.cleaned_data
        if embeddings is None:
            raise ValueError("无向量数据")

        # 获取实际向量
        texts = engine.data_adapter.get_text_data()
        vectors = engine.vectorizer.encode(texts[:max_items])

        # PCA降维
        pca = PCA(n_components=dims, random_state=42)
        reduced = pca.fit_transform(vectors)

        # 构建可视化数据
        points = []
        for i, vec in enumerate(reduced):
            point = {
                "id": i,
                "x": float(vec[0]),
                "y": float(vec[1]),
                "text": texts[i][:100] if i < len(texts) else ""
            }
            if dims == 3:
                point["z"] = float(vec[2])
            points.append(point)

        return {
            "code": 200,
            "msg": f"向量可视化数据获取成功（共{len(points)}条）",
            "data": {
                "points": points,
                "explained_variance_ratio": [float(v) for v in pca.explained_variance_ratio_],
                "total_variance": float(sum(pca.explained_variance_ratio_))
            }
        }

    except ImportError:
        return {
            "code": 500,
            "msg": "缺少sklearn库，请安装: pip install scikit-learn",
            "data": None
        }
    except Exception as e:
        raise convert_to_http_exception(e)


@router.get(
    "/data-stats",
    response_model=BaseResponse,
    summary="数据统计可视化"
)
async def data_statistics(
        engine: SearchEngine = Depends(require_ready_engine)
):
    df = engine.data_adapter.cleaned_data

    # 数值列统计
    numeric_cols = df.select_dtypes(include=['number']).columns
    numeric_stats = {}
    for col in numeric_cols[:5]:  # 限制列数
        numeric_stats[col] = {
            "min": float(df[col].min()),
            "max": float(df[col].max()),
            "mean": float(df[col].mean()),
            "median": float(df[col].median())
        }

    # 类别分布
    categorical_stats = {}
    for col in df.select_dtypes(include=['object']).columns[:3]:
        value_counts = df[col].value_counts().head(10).to_dict()
        categorical_stats[col] = value_counts

    return {
        "code": 200,
        "msg": "数据统计获取成功",
        "data": {
            "numeric_stats": numeric_stats,
            "categorical_stats": categorical_stats,
            "total_records": len(df),
            "total_columns": len(df.columns)
        }
    }