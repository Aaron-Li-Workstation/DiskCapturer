# -*- coding: gbk -*-
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sys
import threading
import mainlib as mnlb

class MainApplication(tk.Tk):
    """主应用程序，界面分为左右两栏。"""

    def __init__(self):
        super().__init__()
        self.title("媒体处理工具")
        self.geometry("800x500")
        self.minsize(700, 400)

        self._create_menu()
        self._create_status_bar()
        self._create_main_panes()

        # 进度相关（线程安全）
        self.progress_value = 0.0
        self.bind("<<UpdateProgress>>", self._on_update_progress)

        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    # ---------- 菜单 ----------
    def _create_menu(self):
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="退出", command=self._on_closing)
        menubar.add_cascade(label="文件", menu=file_menu)
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=self._show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)

    # ---------- 状态栏 ----------
    def _create_status_bar(self):
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    # ---------- 主区域 ----------
    def _create_main_panes(self):
        main_pane = ttk.Frame(self)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left_frame = ttk.LabelFrame(main_pane, text="参数设置", padding="10")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 5))

        right_frame = ttk.LabelFrame(main_pane, text="运行日志", padding="10")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))

        # ---- 左栏控件 ----
        ttk.Label(left_frame, text="源文件夹:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.source_var = tk.StringVar()
        source_entry = ttk.Entry(left_frame, textvariable=self.source_var, width=30)
        source_entry.grid(row=0, column=1, padx=5, pady=5)
        btn_source = ttk.Button(left_frame, text="浏览...", command=self._browse_source)
        btn_source.grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(left_frame, text="目标文件:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.target_var = tk.StringVar()
        target_entry = ttk.Entry(left_frame, textvariable=self.target_var, width=30)
        target_entry.grid(row=1, column=1, padx=5, pady=5)
        btn_target = ttk.Button(left_frame, text="另存为...", command=self._browse_target)
        btn_target.grid(row=1, column=2, padx=5, pady=5)

        # 保存按钮引用以便禁用/启用
        self.btn_execute = ttk.Button(left_frame, text="执行转换", command=self._execute)
        self.btn_execute.grid(row=2, column=0, columnspan=3, pady=20)

        left_frame.columnconfigure(1, weight=1)

        # ---- 右栏日志 ----
        self.log_text = tk.Text(right_frame, height=15, wrap=tk.WORD, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        scrollbar = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)

    # ---------- 浏览回调 ----------
    def _browse_source(self):
        path = filedialog.askdirectory(title="选择源文件夹")
        if path:
            self.source_var.set(path)

    def _browse_target(self):
        file_path = filedialog.asksaveasfilename(
            title="保存目标文件",
            defaultextension=".wim",
            filetypes=[("WIM 映像文件", "*.wim"), ("所有文件", "*.*")]
        )
        if file_path:
            self.target_var.set(file_path)

    # ---------- 执行按钮 ----------
    def _execute(self):
        source = self.source_var.get().strip()
        target = self.target_var.get().strip()
        if not source or not target:
            messagebox.showwarning("参数缺失", "请填写完整的源文件夹和目标文件路径！")
            return

        # 禁用按钮，防止重复点击
        self.btn_execute.config(state=tk.DISABLED)
        self.status_var.set("开始处理...")
        self.update_idletasks()
        self._log("开始执行 DISM 捕获...")

        # 线程安全的进度更新回调（由工作线程调用）
        def thread_safe_update_progress(progress):
            self.progress_value = progress
            self.event_generate("<<UpdateProgress>>")

        # 工作线程函数
        def worker():
            try:
                success = mnlb.create_media(source, target, progress_callback=thread_safe_update_progress)
                # 完成后回到主线程
                self.after(0, lambda: self._on_worker_finished(success, target))
            except Exception as e:
                self.after(0, lambda: self._on_worker_error(e))

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_progress(self, event):
        """主线程中处理进度更新"""
        progress = self.progress_value
        self.status_var.set(f"进度: {progress * 100:.1f}%")
        self.update_idletasks()

    def _on_worker_finished(self, success, target):
        self.btn_execute.config(state=tk.NORMAL)
        if success:
            self.status_var.set("完成")
            self._log("处理成功完成")
            messagebox.showinfo("完成", f"映像已成功保存至：{target}")
        else:
            self.status_var.set("错误")
            self._log("处理失败（DISM 返回非零值）")
            messagebox.showerror("错误", "DISM 捕获失败，请查看日志窗口和命令行输出。")
        self.update_idletasks()

    def _on_worker_error(self, e):
        self.btn_execute.config(state=tk.NORMAL)
        self.status_var.set("异常")
        self._log(f"发生异常: {str(e)}")
        messagebox.showerror("异常", f"处理过程中发生错误：\n{str(e)}")
        self.update_idletasks()

    # ---------- 日志辅助 ----------
    def _log(self, msg):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    # ---------- 其他辅助 ----------
    def _show_about(self):
        messagebox.showinfo("关于", "媒体处理工具 v1.0\n基于 Tkinter 构建")

    def _on_closing(self):
        if messagebox.askokcancel("退出", "确定要退出吗？"):
            self.destroy()


# ---------- 程序入口 ----------
if __name__ == "__main__":
    if not mnlb.run_as_admin():
        sys.exit(1)
    app = MainApplication()
    app.mainloop()