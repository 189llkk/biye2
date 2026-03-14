Page({
  data: {
    testResults: null,
    modelInfo: null,
    loading: false,
    paramsMode: 'default', // default or custom
    threshold: 0.5,
    iterations: 3,
    topk: 5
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
  
  onParamsModeChange(e) {
    this.setData({
      paramsMode: e.detail.value
    });
  },
  
  onThresholdInput(e) {
    this.setData({
      threshold: parseFloat(e.detail.value) || 0.5
    });
  },
  
  onIterationsInput(e) {
    this.setData({
      iterations: parseInt(e.detail.value) || 3
    });
  },
  
  onTopkInput(e) {
    this.setData({
      topk: parseInt(e.detail.value) || 5
    });
  },
  
  runPerformanceTest() {
    this.setData({ loading: true });
    
    // 准备测试参数
    const testData = {
      test_queries: ['测试查询1', '测试查询2', '测试查询3', '语义检索', '数据分析']
    };
    
    // 如果是自定义模式，添加自定义参数
    if (this.data.paramsMode === 'custom') {
      testData.topk = this.data.topk;
      testData.iterations = this.data.iterations;
      testData.confidence_threshold = this.data.threshold;
    } else {
      // 默认模式
      testData.topk = 5;
      testData.iterations = 3;
    }
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/performance/test',
      method: 'POST',
      data: testData,
      success: (res) => {
        this.setData({
          testResults: res.data.data,
          modelInfo: null,
          loading: false
        });
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '性能测试失败',
          icon: 'none'
        });
        console.error('性能测试失败:', err);
      }
    });
  },
  
  getModelInfo() {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/performance/model-info',
      success: (res) => {
        this.setData({
          modelInfo: res.data.data,
          testResults: null,
          loading: false
        });
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '获取模型信息失败',
          icon: 'none'
        });
        console.error('获取模型信息失败:', err);
      }
    });
  }
})