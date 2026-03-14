App({
  onLaunch() {
    // 小程序启动时执行
    console.log('小程序启动');
    
    // 检查登录状态
    this.checkLoginStatus();
  },
  
  checkLoginStatus() {
    const isLoggedIn = wx.getStorageSync('isLoggedIn');
    if (!isLoggedIn) {
      // 未登录，跳转到登录页面
      wx.redirectTo({
        url: '/pages/login/login'
      });
    }
  },
  
  // 退出登录
  logout() {
    wx.removeStorageSync('isLoggedIn');
    wx.removeStorageSync('username');
    wx.redirectTo({
      url: '/pages/login/login'
    });
  }
})