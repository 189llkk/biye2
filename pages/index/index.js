// 全局变量存储搜索结果，防止页面刷新时丢失
let globalResults = [];
let globalCrawlerResults = null;

Page({
  data: {
    searchQuery: '',
    results: [],
    crawlerResults: null,
    loading: false,
    history: [],
    stats: null
  },
  onLoad() {
    console.log('页面加载');
    
    // 暂时禁用登录检查
    // const isLoggedIn = wx.getStorageSync('isLoggedIn');
    // if (!isLoggedIn) {
    //   wx.redirectTo({
    //     url: '/pages/login/login'
    //   });
    //   return;
    // }
    
    this.getHistory();
  },
  
  onShow() {
    // 清空搜索结果，确保连接新数据集后显示新结果
    this.setData({
      results: [],
      crawlerResults: null
    });
    console.log('页面显示，清空搜索结果');
    
    // 重新获取历史记录
    this.getHistory();
  },
  
  onInput(e) {
    this.setData({
      searchQuery: e.detail.value
    });
  },
  
  onSearch() {
    const query = this.data.searchQuery.trim();
    if (!query) {
      wx.showToast({
        title: '请输入搜索关键词',
        icon: 'none'
      });
      return;
    }
    
    this.setData({ loading: true, crawlerResults: null });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/search',
      method: 'GET',
      data: {
        q: query,
        topk: 10
      },
      success: (res) => {
        console.log('搜索API返回数据:', res.data);
        if (res.data && res.data.data && res.data.data.results) {
          console.log('设置搜索结果前的data:', this.data);
          // 直接设置搜索结果，不使用全局变量
          this.setData({
            loading: false,
            results: res.data.data.results,
            crawlerResults: null
          });
          console.log('搜索结果:', res.data.data.results);
          console.log('设置搜索结果后的data:', this.data);
          // 刷新历史记录
          this.getHistory();
        } else {
          this.setData({
            loading: false,
            results: []
          });
          console.error('搜索API返回格式错误:', res.data);
        }
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '搜索失败，请检查网络',
          icon: 'none'
        });
        console.error('搜索失败:', err);
      }
    });
  },
  
  onCrawl() {
    const query = this.data.searchQuery.trim();
    if (!query) {
      wx.showToast({
        title: '请输入搜索关键词',
        icon: 'none'
      });
      return;
    }
    
    this.setData({ loading: true, results: [] });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/search/crawl',
      method: 'GET',
      data: {
        q: query,
        num: 5
      },
      success: (res) => {
        // 直接设置爬虫搜索结果，不使用全局变量
        this.setData({
          loading: false,
          crawlerResults: res.data.data,
          results: []
        });
        // 刷新历史记录
        this.getHistory();
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '爬虫搜索失败，请检查网络',
          icon: 'none'
        });
        console.error('爬虫搜索失败:', err);
      }
    });
  },
  
  getHistory() {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/history',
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
      url: 'http://127.0.0.1:8008/api/v1/history/stats',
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
            url: 'http://127.0.0.1:8008/api/v1/history/clear',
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
  },
  
  getExploreIcon(index) {
    const icons = ['🎬', '📱', '💻', '🔍', '📦', '🎯', '🌟', '🔥', '🚀', '💡'];
    return icons[index % icons.length];
  },
  
  onTagClick(e) {
    const query = e.currentTarget.dataset.query;
    this.setData({ searchQuery: query });
    this.onSearch();
  },
  
  onTagDelete(e) {
    const id = e.currentTarget.dataset.id;
    
    wx.showModal({
      title: '确认删除',
      content: '确定要删除这个搜索历史吗？',
      success: (res) => {
        if (res.confirm) {
          // 发送删除请求到服务器
          wx.request({
            url: 'http://127.0.0.1:8008/api/v1/history/delete',
            method: 'POST',
            data: {
              history_id: id
            },
            success: (res) => {
              wx.showToast({
                title: '删除成功',
                icon: 'success'
              });
              // 重新获取历史记录
              this.getHistory();
            },
            fail: (err) => {
              wx.showToast({
                title: '删除失败，请检查网络',
                icon: 'none'
              });
              console.error('删除历史失败:', err);
            }
          });
        }
      }
    });
  }
})