Page({
  data: {
    history: [],
    stats: null,
    loading: false
  },
  
  onLoad() {
    // 检查登录状态
    const isLoggedIn = wx.getStorageSync('isLoggedIn');
    if (!isLoggedIn) {
      wx.redirectTo({
        url: '/pages/login/login'
      });
      return;
    }
    
    this.getHistory();
  },
  
  onShow() {
    this.getHistory();
  },
  
  getHistory() {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8000/api/v1/history',
      success: (res) => {
        this.setData({
          history: res.data.data || [],
          loading: false
        });
      },
      fail: (err) => {
        this.setData({ loading: false });
        console.error('获取历史记录失败:', err);
      }
    });
  },
  
  getHistoryStats() {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8000/api/v1/history/stats',
      success: (res) => {
        this.setData({
          stats: res.data.data,
          loading: false
        });
      },
      fail: (err) => {
        this.setData({ loading: false });
        console.error('获取历史统计失败:', err);
      }
    });
  },
  
  clearHistory() {
    wx.showModal({
      title: '确认清空',
      content: '确定要清空所有搜索历史吗？',
      success: (res) => {
        if (res.confirm) {
          wx.request({
            url: 'http://127.0.0.1:8000/api/v1/history/clear',
            method: 'POST',
            success: (res) => {
              wx.showToast({
                title: '历史记录已清空',
                icon: 'success'
              });
              this.setData({
                history: [],
                stats: null
              });
            },
            fail: (err) => {
              wx.showToast({
                title: '清空历史失败',
                icon: 'none'
              });
              console.error('清空历史失败:', err);
            }
          });
        }
      }
    });
  },
  
  formatTime(timestamp) {
    const date = new Date(timestamp);
    return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours()}:${String(date.getMinutes()).padStart(2, '0')}`;
  }
})