Page({
  data: {
    dataInfo: null,
    dataPreview: [],
    dataUrl: '',
    loading: false,
    repoData: [],
    datasetKeyword: '',
    onlineDatasets: []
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
    
    this.getDataInfo();
  },
  
  onShow() {
    this.getDataInfo();
  },
  
  getDataInfo() {
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/info',
      success: (res) => {
        this.setData({
          dataInfo: res.data.data
        });
        if (res.data.data.status === 'ready') {
          this.getDataPreview();
        }
      },
      fail: (err) => {
        console.error('获取数据信息失败:', err);
      }
    });
  },
  
  getDataPreview() {
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/preview',
      success: (res) => {
        this.setData({
          dataPreview: res.data.data.preview || []
        });
      },
      fail: (err) => {
        console.error('获取数据预览失败:', err);
      }
    });
  },
  
  onUrlInput(e) {
    this.setData({
      dataUrl: e.detail.value
    });
  },
  
  selectLocalFile() {
    wx.chooseMessageFile({
      count: 1,
      type: 'file',
      extension: ['.csv', '.json', '.xlsx', '.xls'],
      success: (res) => {
        const filePath = res.tempFiles[0].path;
        const fileName = res.tempFiles[0].name;
        
        wx.showToast({
          title: `正在上传文件: ${fileName}`,
          icon: 'loading',
          duration: 10000
        });
        
        // 实现文件上传功能
        wx.uploadFile({
          url: 'http://127.0.0.1:8008/api/v1/data/upload',
          filePath: filePath,
          name: 'file',
          formData: {
            'filename': fileName
          },
          success: (res) => {
            wx.hideToast();
            try {
              const result = JSON.parse(res.data);
              if (result.code === 200) {
                wx.showToast({
                  title: '文件上传成功',
                  icon: 'success'
                });
                // 上传成功后加载数据
                this.loadDataFromUploadedFile(fileName);
              } else {
                wx.showToast({
                  title: `上传失败: ${result.msg}`,
                  icon: 'none'
                });
              }
            } catch (e) {
              wx.showToast({
                title: '上传失败: 服务器响应错误',
                icon: 'none'
              });
            }
          },
          fail: (err) => {
            wx.hideToast();
            wx.showToast({
              title: '上传失败，请检查网络',
              icon: 'none'
            });
            console.error('文件上传失败:', err);
          }
        });
      },
      fail: (err) => {
        console.error('选择文件失败:', err);
      }
    });
  },
  
  loadDataFromUploadedFile(fileName) {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/connect',
      method: 'POST',
      data: {
        file_path: `uploads/${fileName}`,
        auto_clean: true
      },
      success: (res) => {
        const taskId = res.data.data.task_id;
        this.checkTaskStatus(taskId);
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '加载数据失败',
          icon: 'none'
        });
        console.error('加载数据失败:', err);
      }
    });
  },
  
  loadFromUrl() {
    const url = this.data.dataUrl.trim();
    if (!url) {
      wx.showToast({
        title: '请输入数据集链接',
        icon: 'none'
      });
      return;
    }
    
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/connect',
      method: 'POST',
      data: {
        file_path: url,
        auto_clean: true
      },
      success: (res) => {
        const taskId = res.data.data.task_id;
        this.checkTaskStatus(taskId);
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '加载数据失败',
          icon: 'none'
        });
        console.error('加载数据失败:', err);
      }
    });
  },
  
  loadSampleData() {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/connect',
      method: 'POST',
      data: {
        file_path: 'data/data_for_preprocessing.csv',
        auto_clean: true
      },
      success: (res) => {
        const taskId = res.data.data.task_id;
        this.checkTaskStatus(taskId);
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '加载数据失败',
          icon: 'none'
        });
        console.error('加载数据失败:', err);
      }
    });
  },
  
  checkTaskStatus(taskId) {
    wx.request({
      url: `http://127.0.0.1:8008/api/v1/data/task/${taskId}`,
      success: (res) => {
        const status = res.data.data.status;
        if (status === 'completed') {
          this.setData({ loading: false });
          wx.showToast({
            title: '数据加载成功',
            icon: 'success'
          });
          this.getDataInfo();
        } else if (status === 'failed') {
          this.setData({ loading: false });
          wx.showToast({
            title: '数据加载失败',
            icon: 'none'
          });
        } else {
          setTimeout(() => {
            this.checkTaskStatus(taskId);
          }, 1000);
        }
      },
      fail: (err) => {
        this.setData({ loading: false });
        console.error('检查任务状态失败:', err);
      }
    });
  },
  
  disconnectData() {
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/disconnect',
      method: 'POST',
      success: (res) => {
        wx.showToast({
          title: '数据已断开',
          icon: 'success'
        });
        this.setData({
          dataInfo: null,
          dataPreview: []
        });
      },
      fail: (err) => {
        wx.showToast({
          title: '断开数据失败',
          icon: 'none'
        });
        console.error('断开数据失败:', err);
      }
    });
  },
  
  exportData() {
    wx.showActionSheet({
      itemList: ['导出所有数据', '导出检索结果'],
      success: (res) => {
        const exportType = res.tapIndex === 0 ? 'all' : 'search';
        
        wx.showActionSheet({
          itemList: ['导出为CSV', '导出为JSON', '导出为Excel'],
          success: (res) => {
            const format = ['csv', 'json', 'xlsx'][res.tapIndex];
            this.performExport(exportType, format);
          }
        });
      }
    });
  },
  
  performExport(exportType, format) {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/export',
      method: 'POST',
      data: {
        export_type: exportType,
        format: format
      },
      success: (res) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '导出成功',
          icon: 'success'
        });
        // 实际项目中应该下载文件
        console.log('导出结果:', res.data.data);
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '导出失败',
          icon: 'none'
        });
        console.error('导出失败:', err);
      }
    });
  },
  
  getRepoData() {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/repo',
      success: (res) => {
        this.setData({
          repoData: res.data.data || [],
          loading: false
        });
      },
      fail: (err) => {
        this.setData({ loading: false });
        console.error('获取仓库数据失败:', err);
      }
    });
  },
  
  loadRepoData(e) {
    const index = e.currentTarget.dataset.index;
    const repoItem = this.data.repoData[index];
    
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/load-repo',
      method: 'POST',
      data: {
        repo_id: repoItem.id
      },
      success: (res) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '加载成功',
          icon: 'success'
        });
        this.getDataInfo();
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '加载失败',
          icon: 'none'
        });
        console.error('加载仓库数据失败:', err);
      }
    });
  },
  
  deleteRepoData(e) {
    const index = e.currentTarget.dataset.index;
    const repoItem = this.data.repoData[index];
    
    wx.showModal({
      title: '确认删除',
      content: `确定要删除仓库中的"${repoItem.name}"数据吗？`,
      success: (res) => {
        if (res.confirm) {
          this.setData({ loading: true });
          
          wx.request({
            url: 'http://127.0.0.1:8008/api/v1/data/delete-repo',
            method: 'POST',
            data: {
              repo_id: repoItem.id
            },
            success: (res) => {
              this.setData({ loading: false });
              wx.showToast({
                title: '删除成功',
                icon: 'success'
              });
              this.getRepoData();
            },
            fail: (err) => {
              this.setData({ loading: false });
              wx.showToast({
                title: '删除失败',
                icon: 'none'
              });
              console.error('删除仓库数据失败:', err);
            }
          });
        }
      }
    });
  },
  
  onDatasetKeywordInput(e) {
    this.setData({
      datasetKeyword: e.detail.value
    });
  },
  
  searchOnlineDatasets() {
    const keyword = this.data.datasetKeyword.trim();
    if (!keyword) {
      wx.showToast({
        title: '请输入数据集关键字',
        icon: 'none'
      });
      return;
    }
    
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/online-search',
      method: 'GET',
      data: {
        keyword: keyword
      },
      success: (res) => {
        this.setData({
          onlineDatasets: res.data.data || [],
          loading: false
        });
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '搜索失败，请检查网络',
          icon: 'none'
        });
        console.error('搜索在线数据集失败:', err);
      }
    });
  },
  
  downloadDataset(e) {
    const index = e.currentTarget.dataset.index;
    const dataset = this.data.onlineDatasets[index];
    
    wx.showActionSheet({
      itemList: ['下载到默认路径', '选择下载路径'],
      success: (res) => {
        if (res.tapIndex === 0) {
          // 下载到默认路径
          this.performDownload(dataset, 'output_data');
        } else {
          // 选择下载路径
          wx.chooseDirectory({
            success: (res) => {
              this.performDownload(dataset, res.path);
            },
            fail: (err) => {
              console.error('选择目录失败:', err);
            }
          });
        }
      }
    });
  },
  
  performDownload(dataset, savePath) {
    this.setData({ loading: true });
    
    wx.request({
      url: 'http://127.0.0.1:8008/api/v1/data/download',
      method: 'POST',
      data: {
        dataset_id: dataset.id,
        save_path: savePath
      },
      success: (res) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '下载成功',
          icon: 'success'
        });
        // 刷新仓库数据
        this.getRepoData();
      },
      fail: (err) => {
        this.setData({ loading: false });
        wx.showToast({
          title: '下载失败，请检查网络',
          icon: 'none'
        });
        console.error('下载数据集失败:', err);
      }
    });
  }
})