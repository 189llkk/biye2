Page({
  data: {
    username: '',
    password: '',
    loading: false,
    errorMessage: '',
    rememberPassword: false
  },
  
  onLoad() {
    // 检查是否有记住的密码
    const rememberedUser = wx.getStorageSync('rememberedUser');
    if (rememberedUser) {
      this.setData({
        username: rememberedUser.username,
        password: rememberedUser.password,
        rememberPassword: true
      });
    }
  },
  
  onUsernameInput(e) {
    this.setData({
      username: e.detail.value
    });
  },
  
  onPasswordInput(e) {
    this.setData({
      password: e.detail.value
    });
  },
  
  onRememberPassword(e) {
    this.setData({
      rememberPassword: e.detail.value
    });
  },
  
  onForgotPassword() {
    wx.showModal({
      title: '忘记密码',
      content: '请联系管理员重置密码',
      showCancel: false
    });
  },
  
  onWechatLogin() {
    wx.showLoading({ title: '微信登录中...' });
    
    // 模拟微信登录
    // 实际项目中应该调用 wx.login() 和 wx.getUserInfo()
    setTimeout(() => {
      wx.hideLoading();
      
      // 模拟登录成功
      wx.setStorageSync('isLoggedIn', true);
      wx.setStorageSync('username', 'wechat_user');
      
      // 跳转到首页
      wx.switchTab({
        url: '/pages/index/index'
      });
    }, 1000);
  },
  
  onSignUp() {
    wx.showModal({
      title: '注册',
      content: '注册功能暂未开放，请使用现有账号登录',
      showCancel: false
    });
  },
  
  onLogin() {
    const { username, password, rememberPassword } = this.data;
    
    if (!username || !password) {
      this.setData({
        errorMessage: '请输入用户名和密码'
      });
      return;
    }
    
    this.setData({ loading: true, errorMessage: '' });
    
    // 模拟登录API调用
    // 实际项目中应该调用真实的登录API
    setTimeout(() => {
      // 模拟登录成功
      if (username === 'admin' && password === 'admin123') {
        // 保存登录状态
        wx.setStorageSync('isLoggedIn', true);
        wx.setStorageSync('username', username);
        
        // 记住密码
        if (rememberPassword) {
          wx.setStorageSync('rememberedUser', {
            username: username,
            password: password
          });
        } else {
          wx.removeStorageSync('rememberedUser');
        }
        
        // 跳转到首页
        wx.switchTab({
          url: '/pages/index/index'
        });
      } else {
        this.setData({
          loading: false,
          errorMessage: '用户名或密码错误'
        });
      }
    }, 1000);
  }
})