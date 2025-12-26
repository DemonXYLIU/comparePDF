/**
 * PDF 对比工具 - 主脚本
 */

class PDFComparer {
    constructor() {
        // 状态
        this.file1 = null;
        this.file2 = null;
        this.currentPage = 0;
        this.totalPages = 0;
        this.zoomLevel = 100;
        this.viewMode = 'side_by_side';
        this.compareResult = null;
        this.selectedDiffIndex = -1;  // 当前选中的差异索引
        
        // DOM 元素
        this.elements = {
            uploadSection: document.getElementById('uploadSection'),
            loadingSection: document.getElementById('loadingSection'),
            resultSection: document.getElementById('resultSection'),
            uploadBox1: document.getElementById('uploadBox1'),
            uploadBox2: document.getElementById('uploadBox2'),
            file1: document.getElementById('file1'),
            file2: document.getElementById('file2'),
            compareBtn: document.getElementById('compareBtn'),
            backBtn: document.getElementById('backBtn'),
            diffList: document.getElementById('diffList'),
            summaryText: document.getElementById('summaryText'),
            currentPageSpan: document.getElementById('currentPage'),
            totalPagesSpan: document.getElementById('totalPages'),
            prevPage: document.getElementById('prevPage'),
            nextPage: document.getElementById('nextPage'),
            zoomIn: document.getElementById('zoomIn'),
            zoomOut: document.getElementById('zoomOut'),
            zoomLevel: document.getElementById('zoomLevel'),
            themeToggle: document.getElementById('themeToggle'),
            togglePanel: document.getElementById('togglePanel'),
            // 分栏视图元素
            splitView: document.getElementById('splitView'),
            mergedView: document.getElementById('mergedView'),
            leftImage: document.getElementById('leftImage'),
            rightImage: document.getElementById('rightImage'),
            mergedImage: document.getElementById('mergedImage'),
            leftPaneContent: document.getElementById('leftPaneContent'),
            rightPaneContent: document.getElementById('rightPaneContent'),
        };
        
        this.init();
    }
    
    init() {
        this.setupUploadHandlers();
        this.setupEventListeners();
        this.loadTheme();
        this.setupSyncScroll();
    }
    
    setupSyncScroll() {
        const leftPane = this.elements.leftPaneContent;
        const rightPane = this.elements.rightPaneContent;
        
        if (!leftPane || !rightPane) return;
        
        let isSyncing = false;
        
        // 同步左到右
        leftPane.addEventListener('scroll', () => {
            if (isSyncing) return;
            isSyncing = true;
            rightPane.scrollTop = leftPane.scrollTop;
            rightPane.scrollLeft = leftPane.scrollLeft;
            isSyncing = false;
        });
        
        // 同步右到左
        rightPane.addEventListener('scroll', () => {
            if (isSyncing) return;
            isSyncing = true;
            leftPane.scrollTop = rightPane.scrollTop;
            leftPane.scrollLeft = rightPane.scrollLeft;
            isSyncing = false;
        });
        
        // 添加鼠标拖动功能
        this.setupDragScroll(leftPane, rightPane);
        this.setupDragScroll(rightPane, leftPane);
    }
    
    setupDragScroll(pane, syncPane) {
        let isDragging = false;
        let startX, startY, scrollLeft, scrollTop;
        
        pane.addEventListener('mousedown', (e) => {
            if (e.button !== 0) return; // 只响应左键
            isDragging = true;
            pane.style.cursor = 'grabbing';
            startX = e.pageX - pane.offsetLeft;
            startY = e.pageY - pane.offsetTop;
            scrollLeft = pane.scrollLeft;
            scrollTop = pane.scrollTop;
            e.preventDefault();
        });
        
        pane.addEventListener('mouseleave', () => {
            isDragging = false;
            pane.style.cursor = 'grab';
        });
        
        pane.addEventListener('mouseup', () => {
            isDragging = false;
            pane.style.cursor = 'grab';
        });
        
        pane.addEventListener('mousemove', (e) => {
            if (!isDragging) return;
            e.preventDefault();
            const x = e.pageX - pane.offsetLeft;
            const y = e.pageY - pane.offsetTop;
            const walkX = (x - startX) * 1.5; // 拖动速度倍率
            const walkY = (y - startY) * 1.5;
            pane.scrollLeft = scrollLeft - walkX;
            pane.scrollTop = scrollTop - walkY;
        });
    }
    
    setupUploadHandlers() {
        // 文件上传处理
        [
            { box: this.elements.uploadBox1, input: this.elements.file1, num: 1 },
            { box: this.elements.uploadBox2, input: this.elements.file2, num: 2 }
        ].forEach(({ box, input, num }) => {
            // 点击上传
            box.addEventListener('click', (e) => {
                if (!e.target.classList.contains('btn-remove')) {
                    input.click();
                }
            });
            
            // 文件选择
            input.addEventListener('change', (e) => {
                if (e.target.files.length > 0) {
                    this.handleFileSelect(num, e.target.files[0], box);
                }
            });
            
            // 拖拽上传
            box.addEventListener('dragover', (e) => {
                e.preventDefault();
                box.classList.add('dragover');
            });
            
            box.addEventListener('dragleave', (e) => {
                e.preventDefault();
                box.classList.remove('dragover');
            });
            
            box.addEventListener('drop', (e) => {
                e.preventDefault();
                box.classList.remove('dragover');
                
                const files = e.dataTransfer.files;
                if (files.length > 0 && files[0].type === 'application/pdf') {
                    this.handleFileSelect(num, files[0], box);
                    input.files = e.dataTransfer.files;
                }
            });
        });
    }
    
    handleFileSelect(num, file, box) {
        if (num === 1) {
            this.file1 = file;
        } else {
            this.file2 = file;
        }
        
        // 更新 UI
        const placeholder = box.querySelector('.upload-placeholder');
        const fileInfo = box.querySelector('.file-info');
        const fileName = box.querySelector('.file-name');
        const removeBtn = box.querySelector('.btn-remove');
        
        placeholder.hidden = true;
        fileInfo.hidden = false;
        fileName.textContent = file.name;
        box.classList.add('has-file');
        
        // 移除按钮处理
        removeBtn.onclick = (e) => {
            e.stopPropagation();
            this.removeFile(num, box);
        };
        
        this.updateCompareButton();
    }
    
    removeFile(num, box) {
        if (num === 1) {
            this.file1 = null;
            this.elements.file1.value = '';
        } else {
            this.file2 = null;
            this.elements.file2.value = '';
        }
        
        // 恢复 UI
        const placeholder = box.querySelector('.upload-placeholder');
        const fileInfo = box.querySelector('.file-info');
        
        placeholder.hidden = false;
        fileInfo.hidden = true;
        box.classList.remove('has-file');
        
        this.updateCompareButton();
    }
    
    updateCompareButton() {
        this.elements.compareBtn.disabled = !(this.file1 && this.file2);
    }
    
    setupEventListeners() {
        // 比较按钮
        this.elements.compareBtn.addEventListener('click', () => this.compare());
        
        // 返回按钮
        this.elements.backBtn.addEventListener('click', () => this.showUploadSection());
        
        // 页面导航
        this.elements.prevPage.addEventListener('click', () => this.goToPage(this.currentPage - 1));
        this.elements.nextPage.addEventListener('click', () => this.goToPage(this.currentPage + 1));
        
        // 缩放
        this.elements.zoomIn.addEventListener('click', () => this.setZoom(this.zoomLevel + 25));
        this.elements.zoomOut.addEventListener('click', () => this.setZoom(this.zoomLevel - 25));
        
        // 视图切换
        document.querySelectorAll('.btn-toggle[data-view]').forEach(btn => {
            btn.addEventListener('click', async () => {
                const newViewMode = btn.dataset.view;
                if (newViewMode === this.viewMode) return;
                
                document.querySelectorAll('.btn-toggle').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.viewMode = newViewMode;
                
                // 重新请求对比以获取新视图的图像
                await this.recompare();
            });
        });
        
        // 主题切换
        this.elements.themeToggle.addEventListener('click', () => this.toggleTheme());
        
        // 差异面板折叠
        this.elements.togglePanel?.addEventListener('click', () => {
            const diffPanel = document.getElementById('diffPanel');
            const diffList = document.getElementById('diffList');
            const isCollapsed = diffPanel.classList.toggle('collapsed');
            
            // 切换箭头方向
            const svg = this.elements.togglePanel.querySelector('svg');
            if (svg) {
                svg.style.transform = isCollapsed ? 'rotate(180deg)' : 'rotate(0deg)';
            }
        });
    }
    
    async compare() {
        this.showLoadingSection();
        
        const formData = new FormData();
        formData.append('pdf1', this.file1);
        formData.append('pdf2', this.file2);
        formData.append('view_mode', this.viewMode);
        formData.append('dpi', '150');
        
        try {
            const response = await fetch('/api/compare', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.compareResult = result;
                this.showResultSection();
            } else {
                alert('对比失败: ' + result.error);
                this.showUploadSection();
            }
        } catch (error) {
            console.error('对比失败:', error);
            alert('对比失败，请稍后重试');
            this.showUploadSection();
        }
    }
    
    async recompare() {
        // 用于视图切换时重新请求
        if (!this.file1 || !this.file2) return;
        
        this.showLoadingSection();
        
        const formData = new FormData();
        formData.append('pdf1', this.file1);
        formData.append('pdf2', this.file2);
        formData.append('view_mode', this.viewMode);
        formData.append('dpi', '150');
        
        try {
            const response = await fetch('/api/compare', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.compareResult = result;
                this.showResultSection();
            } else {
                alert('切换视图失败: ' + result.error);
                this.showResultSection(); // 保持在结果页面
            }
        } catch (error) {
            console.error('切换视图失败:', error);
            alert('切换视图失败，请稍后重试');
            this.showResultSection();
        }
    }
    
    showUploadSection() {
        this.elements.uploadSection.hidden = false;
        this.elements.loadingSection.hidden = true;
        this.elements.resultSection.hidden = true;
    }
    
    showLoadingSection() {
        this.elements.uploadSection.hidden = true;
        this.elements.loadingSection.hidden = false;
        this.elements.resultSection.hidden = true;
    }
    
    showResultSection() {
        this.elements.uploadSection.hidden = true;
        this.elements.loadingSection.hidden = true;
        this.elements.resultSection.hidden = false;
        
        this.totalPages = this.compareResult.total_pages;
        this.currentPage = 0;
        
        this.updateSummary();
        this.updatePageNav();
        this.updateImage();
        this.updateDiffList();
    }
    
    updateSummary() {
        const { total_pages, total_diffs } = this.compareResult;
        this.elements.summaryText.textContent = 
            `共 ${total_pages} 页，发现 ${total_diffs} 处差异`;
    }
    
    updatePageNav() {
        this.elements.currentPageSpan.textContent = this.currentPage + 1;
        this.elements.totalPagesSpan.textContent = this.totalPages;
        this.elements.prevPage.disabled = this.currentPage <= 0;
        this.elements.nextPage.disabled = this.currentPage >= this.totalPages - 1;
    }
    
    goToPage(page) {
        if (page >= 0 && page < this.totalPages) {
            this.currentPage = page;
            this.updatePageNav();
            this.updateImage();
            this.updateDiffList();
            this.clearHighlight();  // 切换页面时清除高亮
        }
    }
    
    updateImage() {
        const page = this.compareResult.pages[this.currentPage];
        if (!page) return;
        
        const scale = this.zoomLevel / 100;
        
        if (this.viewMode === 'side_by_side') {
            // 显示分栏视图，隐藏合并视图
            this.elements.splitView.style.display = 'flex';
            this.elements.mergedView.style.display = 'none';
            
            // 设置左边图像
            if (page.images.left) {
                this.elements.leftImage.src = `data:image/png;base64,${page.images.left}`;
                this.elements.leftImage.style.transform = `scale(${scale})`;
                this.elements.leftImage.style.transformOrigin = 'top left';
            }
            
            // 设置右边图像
            if (page.images.right) {
                this.elements.rightImage.src = `data:image/png;base64,${page.images.right}`;
                this.elements.rightImage.style.transform = `scale(${scale})`;
                this.elements.rightImage.style.transformOrigin = 'top left';
            }
        } else {
            // 显示合并视图，隐藏分栏视图
            this.elements.splitView.style.display = 'none';
            this.elements.mergedView.style.display = 'flex';
            
            const imageData = page.images.combined || page.images.diff;
            if (imageData) {
                this.elements.mergedImage.src = `data:image/png;base64,${imageData}`;
                this.elements.mergedImage.style.transform = `scale(${scale})`;
                this.elements.mergedImage.style.transformOrigin = 'top center';
            }
        }
    }
    
    updateDiffList() {
        const page = this.compareResult.pages[this.currentPage];
        if (!page) return;
        
        const diffList = this.elements.diffList;
        diffList.innerHTML = '';
        
        if (page.text_diffs.length === 0) {
            diffList.innerHTML = '<div class="diff-item"><span class="diff-text" style="color: var(--color-text-muted)">此页无文本差异</span></div>';
            return;
        }
        
        page.text_diffs.forEach((diff, index) => {
            const item = document.createElement('div');
            item.className = 'diff-item';
            item.dataset.index = index;
            
            const badgeClass = diff.type === 'delete' ? 'delete' : 
                               diff.type === 'add' ? 'add' : 'change';
            const badgeText = diff.type === 'delete' ? '删除' : 
                              diff.type === 'add' ? '新增' : '修改';
            
            let contentHtml = '';
            
            if (diff.type === 'change') {
                // 修改类型：显示前后对比
                const text1 = diff.text1.length > 50 ? diff.text1.substring(0, 50) + '...' : diff.text1;
                const text2 = diff.text2.length > 50 ? diff.text2.substring(0, 50) + '...' : diff.text2;
                contentHtml = `
                    <div class="diff-change-detail">
                        <div class="diff-before"><span class="diff-label">前:</span> ${this.escapeHtml(text1)}</div>
                        <div class="diff-after"><span class="diff-label">后:</span> ${this.escapeHtml(text2)}</div>
                    </div>
                `;
            } else {
                // 删除或新增：只显示一个文本
                const displayText = diff.type === 'delete' ? diff.text1 : diff.text2;
                const truncatedText = displayText.length > 100 ? 
                    displayText.substring(0, 100) + '...' : displayText;
                contentHtml = `<div class="diff-text">${this.escapeHtml(truncatedText)}</div>`;
            }
            
            item.innerHTML = `
                <span class="diff-badge ${badgeClass}">${badgeText}</span>
                <div class="diff-content">
                    ${contentHtml}
                    <div class="diff-page">第 ${this.currentPage + 1} 页</div>
                </div>
            `;
            
            // 添加点击事件以高亮选中
            item.addEventListener('click', () => {
                // 移除其他项的选中状态
                diffList.querySelectorAll('.diff-item').forEach(i => i.classList.remove('selected'));
                // 选中当前项
                item.classList.add('selected');
            });
            
            diffList.appendChild(item);
        });
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    setZoom(level) {
        this.zoomLevel = Math.max(25, Math.min(500, level));
        this.elements.zoomLevel.textContent = `${this.zoomLevel}%`;
        this.updateImage();
    }
    
    showDiffHighlight(diff) {
        const overlay = this.elements.highlightOverlay;
        if (!overlay) return;
        
        // 清除现有高亮
        overlay.innerHTML = '';
        
        if (!diff.pixel_position) {
            // 没有位置信息，隐藏高亮框
            return;
        }
        
        const pos = diff.pixel_position;
        const scale = this.zoomLevel / 100;
        const page = this.compareResult.pages[this.currentPage];
        const layout = page?.layout || { left_width: 0, right_offset: 0, gap: 20 };
        
        // 计算实际位置
        let actualX = pos.x;
        let actualY = pos.y;
        
        // 左右对比视图时，根据差异类型决定显示在左边还是右边
        if (this.viewMode === 'side_by_side') {
            if (diff.type === 'add') {
                // 新增的内容在右边显示
                actualX = layout.right_offset + pos.x;
            } else if (diff.type === 'delete') {
                // 删除的内容在左边显示
                // 位置不变
            } else {
                // 修改的内容，在两边都显示，默认显示在右边
                actualX = layout.right_offset + pos.x;
            }
        }
        // 合并视图时，位置直接使用原始坐标
        
        // 创建高亮框
        const highlight = document.createElement('div');
        highlight.className = 'diff-highlight';
        
        // 设置位置和大小
        highlight.style.left = `${actualX * scale}px`;
        highlight.style.top = `${actualY * scale}px`;
        highlight.style.width = `${pos.width * scale}px`;
        highlight.style.height = `${pos.height * scale}px`;
        
        // 根据差异类型设置颜色
        if (diff.type === 'delete') {
            highlight.classList.add('delete');
        } else if (diff.type === 'add') {
            highlight.classList.add('add');
        } else {
            highlight.classList.add('change');
        }
        
        overlay.appendChild(highlight);
        
        // 滚动到高亮位置
        const container = document.getElementById('compareView');
        if (container) {
            container.scrollTo({
                top: actualY * scale - 100,
                left: actualX * scale - 100,
                behavior: 'smooth'
            });
        }
    }
    
    clearHighlight() {
        if (this.elements.highlightOverlay) {
            this.elements.highlightOverlay.innerHTML = '';
        }
        this.selectedDiffIndex = -1;
    }
    
    toggleTheme() {
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        document.documentElement.setAttribute('data-theme', isDark ? 'light' : 'dark');
        localStorage.setItem('theme', isDark ? 'light' : 'dark');
    }
    
    loadTheme() {
        const savedTheme = localStorage.getItem('theme') || 'light';
        document.documentElement.setAttribute('data-theme', savedTheme);
    }
}

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    window.pdfComparer = new PDFComparer();
});
