# 采集工具与证据口径

## 工具选型

| 需要回答的问题 | 采集方式 | 不能据此推断 |
|---|---|---|
| 哪个算子/阶段耗时 | PyTorch profiler CPU/CUDA activity、阶段 record_function/NVTX | CPU 提交耗时不是 GPU 完成耗时；Python 栈不保证覆盖 C++/反向 |
| PyTorch 张量何时申请/释放 | allocator memory history + snapshot，memory_viz | 不包含绕过该分配器的 CUDA 分配，不自动识别权重/梯度 |
| CUDA/NCCL 分配及通信、跨进程时间线 | Nsight Systems CUDA trace、NVTX、支持的内存追踪/回溯 | 未采到的驱动内部资源不能从差额命名；API 名不等于用途 |
| 物理显存和角色残留 | NVML 整卡和进程采样，PyTorch allocated/reserved 同时采样 | NVML 是容量采样，不是带栈的分配日志 |
| CPU 内存来源 | 主机、cgroup、RSS/PSS、张量账本；必要时原生 CPU 堆分析器 | Python tracemalloc 不覆盖全部原生张量/库内存 |

先检查实际安装版本的 API 签名、`nsys --version`、`nsys profile --help` 和导出 schema，再用相应官方文档核对。不硬编码跨版本通用的 Nsight 参数、SQLite 表名或私有 PyTorch API。记录实际支持的功能。原生采集需要权限或不可用时写明具体限制，不能悄悄退化后宣称覆盖相同。

## PyTorch 接入重点

- profiler 上下文放在真正执行计算的 worker，不只包 driver。按需求启用 CPU/CUDA activities、profile_memory、with_stack、record_shapes；shape/stack 可能增加开销或延长对象存活。
- schedule 的 wait/warmup/active 与 `prof.step()` 调用单位对应；明确“step”是微批还是优化器步。导出每 worker 独立 trace，验证窗口真的含关键阶段。
- memory history 在目标分配之前启用，配置历史容量并检查是否覆盖/淘汰。快照包含当前状态不代表包含全部历史分配栈；ghost block 要注明证据不足。
- 检查 GPU 活动实际存在，不能以 CPU-only trace 冒充 CUDA 分析。采集调用栈后打开至少一个目标分配和释放样本；C++ 符号不足时给出缺口。
- 张量账本记录语义名称、shape、dtype、device、storage 地址/容量，按 storage 去重，与快照地址对齐。地址会复用，需生命周期与时刻共同匹配。仅凭源码行、颜色或大小比例不能断言用途。
- 不为计时在每个算子后插全局 synchronize；这会破坏并行。需要隔离测量时明确单独实验，CUDA events 读数需等完成，且说明所用 stream。

## 非 PyTorch 分配与初始化对照

- `torch.cuda.device_memory_used()` 返回设备使用总量，不是“非 PyTorch 分配量”。整卡减本进程 reserved 会混入其他进程；先对齐同卡、同进程与同一时间窗口。
- 同一短场景按需记录：空进程、CUDA 初始化、库加载、通信器创建、模型/缓存创建、休眠、销毁、退出。每步保留原生事件、NVML、PyTorch 数据以及实际完成边界。
- 先测采集器自身是否创建 CUDA 上下文、额外线程/缓冲；控制实验除目标变量外条件相同。初始化增量只能定位阶段，不能单靠差值给每个字节贴库标签。
- 区分 cudaMalloc/free、内存池异步申请、驱动虚拟地址 reserve/map/unmap、物理 backing、IPC 导入和多播映射；不能把虚拟地址范围或共享别名重复算作物理显存。
- 分配栈无符号、启动后附加漏初始事件、追踪不支持特定 API、驱动内部无可见事件等，都可能保留不可归因差额。一次新的检查应能够区分至少两个候选解释。

## 对账规则

- 保留原始字节，GiB = bytes / 2^30。物理 GPU UUID 与 CUDA_VISIBLE_DEVICES 内编号分别记录；host/container PID 做映射。
- reserved 包含 allocated 和缓存，二者不可相加。reserved−allocated 不保证全是立即可复用空闲块，检查 pending free、碎片和私有池。
- NVML 进程值减 reserved 是待核对差额，不默认全归 NCCL。单进程 memory_viz 不能代表整卡；不同时间的峰值不能相减。
- 主机 MemAvailable、容器 memory.current、anon/file/shmem/events、各进程 RSS/PSS 分别记账。shmem 通常已含在 cgroup file 中，不能重复相加；共享 RSS 不能简单求和。没有 memory.peak 时报告采样峰值。
- CPU BF16 备份、FP32 主权重、梯度、优化器 m/v、打包缓存和 pinned staging 独立核对；CPU 副本存在不证明 GPU 无副本。
- KV cache、GDN/混合注意力状态、CUDA Graph 私有池、NCCL 资源按实际后端与模型区分；“sleep”不等于进程显存清零。

## veRL / KT 场景额外检查

检查实际使用的 trainer 版本与同步/异步路径，分别采 Actor 和 rollout 进程。覆盖旧概率、训练微批、重计算、梯度累积、CPU 优化器、参数回传和权重发布；CPU 专家另拆布局/打包、前后向及激活/梯度搬运。核对完整微批/rank/层计数与参数实际更新，不能把仅 rollout 成功当训练成功。样本和长度应与对照一致，推理启用 CUDA Graph 不代表 Actor 启用。
