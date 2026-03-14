Page({
  data: {
    vectorData: null,
    dataStats: null,
    loading: false
  },
  
  onLoad() {
    // 暂时禁用登录检查
    // const isLoggedIn = wx.getStorageSync('isLoggedIn');
    // if (!isLoggedIn) {
    //   wx.redirectTo({
    //     url: '/pages/login/login'
    //   });
    //   return;
    // }
    
    // 页面加载时执行
  },
  
  getVectorVisualization() {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/visualization/vectors',
      data: {
        max_items: 200,
        dims: 2
      },
      success: (res) => {
        this.setData({
          vectorData: res.data.data,
          dataStats: null,
          loading: false
        });
        // 绘制向量分布
        this.drawVectorVisualization();
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '获取向量分布失败',
          icon: 'none'
        });
        console.error('获取向量分布失败:', err);
      }
    });
  },
  
  drawVectorVisualization() {
    const vectorData = this.data.vectorData;
    if (!vectorData || !vectorData.points) return;
    
    const ctx = wx.createCanvasContext('vectorCanvas');
    const canvasWidth = 750; // 假设画布宽度为750rpx
    const canvasHeight = 400;
    
    // 清空画布
    ctx.clearRect(0, 0, canvasWidth, canvasHeight);
    
    // 绘制坐标轴
    ctx.setStrokeStyle('#999');
    ctx.setLineWidth(1);
    ctx.beginPath();
    ctx.moveTo(50, 350);
    ctx.lineTo(700, 350);
    ctx.moveTo(50, 50);
    ctx.lineTo(50, 350);
    ctx.stroke();
    
    // 绘制数据点
    const points = vectorData.points;
    const maxX = Math.max(...points.map(p => p[0]));
    const minX = Math.min(...points.map(p => p[0]));
    const maxY = Math.max(...points.map(p => p[1]));
    const minY = Math.min(...points.map(p => p[1]));
    
    const xRange = maxX - minX || 1;
    const yRange = maxY - minY || 1;
    
    points.forEach((point, index) => {
      const x = 50 + (point[0] - minX) / xRange * 650;
      const y = 350 - (point[1] - minY) / yRange * 300;
      
      // 绘制点
      ctx.setFillStyle('#1890ff');
      ctx.beginPath();
      ctx.arc(x, y, 5, 0, 2 * Math.PI);
      ctx.fill();
      
      // 绘制点的序号
      ctx.setFillStyle('#333');
      ctx.setFontSize(12);
      ctx.fillText(index + 1, x + 10, y + 5);
    });
    
    // 绘制标题
    ctx.setFillStyle('#333');
    ctx.setFontSize(16);
    ctx.fillText('向量分布散点图', 300, 30);
    
    ctx.draw();
  },
  
  getDataStatistics() {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/visualization/data-stats',
      success: (res) => {
        this.setData({
          dataStats: res.data.data,
          vectorData: null,
          loading: false
        });
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '获取数据统计失败',
          icon: 'none'
        });
        console.error('获取数据统计失败:', err);
      }
    });
  }
})