import pandas as pd
import numpy as np
import pickle
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
from datetime import datetime

class InteractiveTradingLabeler:
    def __init__(self, data):
        """
        初始化标注工具
        
        Args:
            data: 包含OHLCV数据的DataFrame，需要有datetime索引
        """
        self.data = data.reset_index() if 'datetime' not in data.columns else data
        self.labels = []  # 存储标注点
        self.fig = None
        self.current_mode = 'buy'  # 当前模式: buy, sell, delete
        
    def create_interactive_chart(self):
        """创建交互式K线图"""
        # 创建子图
        self.fig = make_subplots(
            rows=2, cols=1, 
            shared_xaxes=True,
            vertical_spacing=0.05,
            row_heights=[0.7, 0.3],
            subplot_titles=('价格图表 - 点击添加标注 (绿色:买入, 红色:卖出)', '成交量'),
            specs=[[{"secondary_y": False}], [{"secondary_y": False}]]
        )
        
        # 添加K线图 - 增加灵敏度设置
        self.fig.add_trace(
            go.Candlestick(
                x=self.data['datetime'],
                open=self.data['open'],
                high=self.data['high'],
                low=self.data['low'],
                close=self.data['close'],
                name='K线',
                increasing_line_color='red',  # 上涨为红色
                decreasing_line_color='green',  # 下跌为绿色
                # 增加悬停和点击的灵敏度
                hoverinfo='all',
                hoverlabel=dict(
                    bgcolor="white",
                    font_size=12,
                    font_family="Arial"
                )
            ),
            row=1, col=1
        )
        
        # 添加成交量
        colors = ['green' if close >= open else 'red' 
                 for close, open in zip(self.data['close'], self.data['open'])]
        
        self.fig.add_trace(
            go.Bar(
                x=self.data['datetime'],
                y=self.data['volume'],
                marker_color=colors,
                name='成交量',
                hoverinfo='y+name',
                hovertemplate='成交量: %{y:.0f}<extra></extra>'
            ),
            row=2, col=1
        )
        
        # 添加透明的散点图来增加点击区域
        self.fig.add_trace(
            go.Scatter(
                x=self.data['datetime'],
                y=self.data['close'],  # 使用收盘价作为y坐标
                mode='markers',
                marker=dict(
                    size=20,  # 增大点击区域
                    color='rgba(0,0,0,0)',  # 完全透明
                    opacity=0
                ),
                name='点击区域',
                hoverinfo='skip',  # 跳过悬停信息
                showlegend=False
            ),
            row=1, col=1
        )
        
        # 添加已有的标注点
        self._plot_existing_labels()
        
        # 更新布局 - 优化交互体验
        self.fig.update_layout(
            title=dict(
                text='交易信号标注工具 - 点击K线添加标注 (切换: B=买入, S=卖出, D=删除)',
                x=0.5,
                xanchor='center'
            ),
            xaxis_title='时间',
            height=800,
            showlegend=True,
            dragmode='zoom',
            # 修改为单一悬停模式，避免标注点干扰
            hovermode='x',
            # 提高悬停灵敏度
            hoverdistance=100,
            spikedistance=1000,
            # 点击灵敏度
            clickmode='event+select',
            # 悬停样式
            hoverlabel=dict(
                bgcolor="white",
                bordercolor="black",
                font=dict(size=12)
            )
        )
        
        # 配置坐标轴
        self.fig.update_xaxes(
            rangeslider_visible=False,
            rangeselector=dict(
                buttons=list([
                    dict(count=1, label="1d", step="day", stepmode="backward"),
                    dict(count=7, label="1w", step="day", stepmode="backward"),
                    dict(count=1, label="1m", step="month", stepmode="backward"),
                    dict(count=1, label="YTD", step="year", stepmode="todate"),
                    dict(step="all")
                ])
            ),
            # 添加悬停十字线
            showspikes=True,
            spikethickness=1,
            spikecolor="grey",
            spikemode="across",
            spikesnap="cursor"
        )
        
        self.fig.update_yaxes(
            title_text="价格", 
            row=1, 
            col=1,
            # 添加悬停十字线
            showspikes=True,
            spikethickness=1,
            spikecolor="grey",
            spikemode="across",
            spikesnap="cursor"
        )
        
        self.fig.update_yaxes(
            title_text="成交量", 
            row=2, 
            col=1
        )
        
        # 单独配置每个trace的悬停行为，避免使用update_traces
        # K线图的悬停行为已经在add_trace时设置
        
        return self.fig
    
    def _plot_existing_labels(self):
        """在图表上绘制已存在的标注点"""
        if not self.labels:
            return
            
        buy_times = [label['timestamp'] for label in self.labels if label['type'] == 'buy']
        buy_prices = [label['price'] for label in self.labels if label['type'] == 'buy']
        
        sell_times = [label['timestamp'] for label in self.labels if label['type'] == 'sell']
        sell_prices = [label['price'] for label in self.labels if label['type'] == 'sell']
        
        # 添加买入点标注
        if buy_times:
            self.fig.add_trace(
                go.Scatter(
                    x=buy_times,
                    y=buy_prices,
                    mode='markers+text',
                    marker=dict(
                        symbol='triangle-up',
                        size=15,
                        color='green',
                        line=dict(width=2, color='darkgreen')
                    ),
                    text=["买入"] * len(buy_times),
                    textposition="top center",
                    textfont=dict(color='green', size=10),
                    name='买入点',
                    # 完全禁用悬停功能
                    hoverinfo='skip',
                    hovertemplate='',
                    showlegend=True
                ),
                row=1, col=1
            )
        
        # 添加卖出点标注
        if sell_times:
            self.fig.add_trace(
                go.Scatter(
                    x=sell_times,
                    y=sell_prices,
                    mode='markers+text',
                    marker=dict(
                        symbol='triangle-down',
                        size=15,
                        color='red',
                        line=dict(width=2, color='darkred')
                    ),
                    text=["卖出"] * len(sell_times),
                    textposition="bottom center",
                    textfont=dict(color='red', size=10),
                    name='卖出点',
                    # 完全禁用悬停功能
                    hoverinfo='skip',
                    hovertemplate='',
                    showlegend=True
                ),
                row=1, col=1
            )
        
        # 添加专门的悬停信息层（只在鼠标悬停在标注点上时显示）
        self._add_label_hover_info()
    
    def _add_label_hover_info(self):
        """添加标注点的悬停信息层"""
        if not self.labels:
            return
            
        # 为每个标注点添加单独的悬停信息
        for i, label in enumerate(self.labels):
            hover_text = f"<b>{'买入' if label['type'] == 'buy' else '卖出'}</b><br>时间: {label['timestamp']}<br>价格: {label['price']:.4f}"
            
            self.fig.add_trace(
                go.Scatter(
                    x=[label['timestamp']],
                    y=[label['price']],
                    mode='markers',
                    marker=dict(
                        size=8,  # 小范围悬停区域
                        color='rgba(0,0,0,0)',  # 完全透明
                        opacity=0
                    ),
                    name=f"{'买入' if label['type'] == 'buy' else '卖出'}点-悬停{i}",
                    hovertemplate=hover_text + '<extra></extra>',
                    showlegend=False,
                    # 只在鼠标直接悬停时显示
                    hoverinfo='text',
                    hoverlabel=dict(
                        bgcolor="lightgreen" if label['type'] == 'buy' else "lightcoral",
                        bordercolor="darkgreen" if label['type'] == 'buy' else "darkred",
                        font=dict(size=12, color="black")
                    )
                ),
                row=1, col=1
            )
    
    def handle_click(self, click_data):
        """
        处理点击事件
        
        Args:
            click_data: Plotly点击事件数据
        """
        if click_data is None or 'points' not in click_data or not click_data['points']:
            print("无效的点击数据")
            return
            
        try:
            point_data = click_data['points'][0]
            print(f"点击数据: {point_data}")  # 调试信息
            
            # 检查是否点击的是悬停信息层（避免误操作）
            curve_number = point_data.get('curveNumber', -1)
            trace_name = self.fig.data[curve_number].name if curve_number < len(self.fig.data) else ""
            
            # 如果是悬停信息层的点击，跳过处理
            if '悬停' in str(trace_name):
                print("点击的是悬停信息层，跳过处理")
                return
            
            # 获取点击的时间
            x_val = point_data.get('x')
            if x_val is None:
                print("无法获取点击时间")
                return
            
            # 获取点击的价格 - 多种方式尝试
            y_val = None
            
            # 方式1: 直接获取y坐标
            if 'y' in point_data:
                y_val = point_data['y']
                print(f"方式1获取价格: {y_val}")
            
            # 方式2: 从K线数据中获取（如果点击的是具体的K线点）
            if y_val is None and 'pointNumber' in point_data:
                point_index = point_data['pointNumber']
                if point_index < len(self.data):
                    # 使用收盘价作为默认价格
                    y_val = self.data.iloc[point_index]['close']
                    print(f"方式2获取价格(收盘价): {y_val}")
            
            # 方式3: 从K线的具体价格字段获取
            if y_val is None:
                for price_field in ['close', 'open', 'high', 'low']:
                    if price_field in point_data:
                        y_val = point_data[price_field]
                        print(f"方式3获取价格({price_field}): {y_val}")
                        break
            
            # 方式4: 从自定义的散点图点击区域获取
            if y_val is None and curve_number == 2:  # 这是我们添加的透明散点图
                point_index = point_data.get('pointNumber')
                if point_index is not None and point_index < len(self.data):
                    y_val = self.data.iloc[point_index]['close']
                    print(f"方式4获取价格(散点图): {y_val}")
            
            if y_val is None:
                print("无法获取有效的价格信息")
                return
            
            print(f"点击位置: 时间={x_val}, 价格={y_val:.4f}, 模式={self.current_mode}")
            
            # 确定是K线图上的点击（包括透明散点图）
            curve_number = point_data.get('curveNumber', -1)
            if curve_number in [0, 2]:  # K线图或透明散点图
                if self.current_mode == 'delete':
                    self._delete_nearest_label(x_val, y_val)
                else:
                    self._add_label(x_val, y_val, self.current_mode)
                
                # 重新绘制图表
                self._update_chart()
            else:
                print(f"点击的不是K线图区域，曲线编号: {curve_number}")
                
        except Exception as e:
            print(f"处理点击时出错: {e}")
            import traceback
            traceback.print_exc()
    
    def _add_label(self, timestamp, price, label_type):
        """添加标注点"""
        # 检查是否已存在相近的标注
        timestamp = pd.to_datetime(timestamp)
        for label in self.labels:
            label_time = pd.to_datetime(label['timestamp'])
            time_diff = abs((label_time - timestamp).total_seconds())
            if time_diff < 3600:  # 1小时内认为重复
                print("该位置附近已有标注，请选择其他位置")
                return
        
        label = {
            'timestamp': timestamp,
            'type': label_type,
            'price': price,
            'datetime_str': str(timestamp)
        }
        
        self.labels.append(label)
        action = "买入" if label_type == 'buy' else "卖出"
        print(f"添加{action}标注: 时间={timestamp}, 价格={price:.4f}")
        print(f"当前标注总数: {len(self.labels)}")
    
    def _delete_nearest_label(self, x_val, y_val):
        """删除最近的标注点"""
        if not self.labels:
            print("没有标注可删除")
            return
            
        x_val = pd.to_datetime(x_val)
        min_distance = float('inf')
        label_to_delete = None
        
        for label in self.labels:
            label_time = pd.to_datetime(label['timestamp'])
            time_diff = abs((label_time - x_val).total_seconds())
            price_diff = abs(label['price'] - y_val)
            distance = time_diff + price_diff * 1000  # 加权距离
            
            if distance < min_distance:
                min_distance = distance
                label_to_delete = label
        
        if label_to_delete and min_distance < 3600 * 24:  # 1天内的点
            self.labels.remove(label_to_delete)
            action = "买入" if label_to_delete['type'] == 'buy' else "卖出"
            print(f"删除{action}标注: 时间={label_to_delete['timestamp']}")
            print(f"剩余标注数: {len(self.labels)}")
        else:
            print("未找到可删除的标注点")
    
    def _update_chart(self):
        """更新图表显示"""
        if self.fig is None:
            return
            
        # 清除所有痕迹（保留K线、成交量和透明散点图）
        traces_to_keep = 3  # 前三个痕迹是K线、成交量和透明散点图
        while len(self.fig.data) > traces_to_keep:
            self.fig.data = self.fig.data[:-1]
        
        # 重新添加标注点
        self._plot_existing_labels()
    
    def set_mode(self, mode):
        """设置当前模式"""
        if mode in ['buy', 'sell', 'delete']:
            self.current_mode = mode
            mode_text = {'buy': '买入', 'sell': '卖出', 'delete': '删除'}[mode]
            print(f"当前模式: {mode_text}")
            return f"当前模式: {mode_text}"
        else:
            print("模式必须是 'buy', 'sell' 或 'delete'")
            return "当前模式: 买入"
    
    def save_labels(self, filename):
        """保存标注数据"""
        if self.labels:
            # 转换为DataFrame
            labels_df = pd.DataFrame(self.labels)
            # 确保时间格式正确
            labels_df['timestamp'] = pd.to_datetime(labels_df['timestamp'])
            labels_df.to_csv(filename, index=False)
            result = f"标注数据已保存到: {filename}, 共{len(self.labels)}个标注点"
            print(result)
            return result
        else:
            result = "没有标注数据可保存"
            print(result)
            return result
    
    def load_labels(self, filename):
        """加载标注数据"""
        try:
            labels_df = pd.read_csv(filename)
            labels_df['timestamp'] = pd.to_datetime(labels_df['timestamp'])
            self.labels = labels_df.to_dict('records')
            result = f"从 {filename} 加载了 {len(self.labels)} 个标注点"
            print(result)
            self._update_chart()
            return result
        except FileNotFoundError:
            result = f"文件 {filename} 不存在"
            print(result)
            return result
        except Exception as e:
            result = f"加载标注数据时出错: {e}"
            print(result)
            return result
    
    def get_label_stats(self):
        """获取标注统计信息"""
        if not self.labels:
            return "暂无标注数据"
        
        buy_count = len([l for l in self.labels if l['type'] == 'buy'])
        sell_count = len([l for l in self.labels if l['type'] == 'sell'])
        
        return f"总标注数: {len(self.labels)} (买入: {buy_count}, 卖出: {sell_count})"
    
    def to_dict(self):
        """将标注器状态转换为字典"""
        return {
            'labels': self.labels,
            'current_mode': self.current_mode
        }
    
    def from_dict(self, data):
        """从字典恢复标注器状态"""
        self.labels = data.get('labels', [])
        self.current_mode = data.get('current_mode', 'buy')

# 使用Dash实现的完整Web应用版本
def create_dash_app(data):
    """使用Dash创建完整的Web标注应用"""
    try:
        import dash
        from dash import dcc, html, Input, Output, State, callback_context
        import dash_bootstrap_components as dbc
        
        app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
        
        # 初始化标注器
        labeler = InteractiveTradingLabeler(data)
        initial_fig = labeler.create_interactive_chart()
        
        app.layout = dbc.Container([
            dbc.Row([
                dbc.Col([
                    html.H1("交易信号标注工具", className="text-center mb-4"),
                ])
            ]),
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4("控制面板", className="card-title"),
                            dbc.Row([
                                dbc.Col([
                                    dbc.Button("买入模式(B)", id="btn-buy", color="success", className="me-2", n_clicks=0),
                                    dbc.Button("卖出模式(S)", id="btn-sell", color="danger", className="me-2", n_clicks=0),
                                    dbc.Button("删除模式(D)", id="btn-delete", color="warning", className="me-2", n_clicks=0),
                                ], width=8),
                                dbc.Col([
                                    html.Div(id="current-mode", children="当前模式: 买入", 
                                            className="fw-bold fs-5")
                                ], width=4)
                            ]),
                            dbc.Row([
                                dbc.Col([
                                    dbc.Button("保存标注", id="btn-save", color="primary", className="me-2 mt-2", n_clicks=0),
                                    dbc.Button("加载标注", id="btn-load", color="secondary", className="me-2 mt-2", n_clicks=0),
                                    dcc.Input(id="filename-input", type="text", placeholder="文件名", 
                                             value="trading_labels.csv", className="mt-2"),
                                ], className="mt-2")
                            ]),
                            dbc.Row([
                                dbc.Col([
                                    html.Div(id="label-stats", className="mt-2 fw-bold")
                                ])
                            ]),
                            dbc.Row([
                                dbc.Col([
                                    html.Div(id="status-message", className="mt-2 text-info")
                                ])
                            ])
                        ])
                    ], className="mb-3")
                ])
            ]),
            dbc.Row([
                dbc.Col([
                    dcc.Graph(
                        id="trading-chart",
                        figure=initial_fig,
                        config={
                            'displayModeBar': True,
                            'scrollZoom': True,
                            'displaylogo': False,
                            'modeBarButtonsToAdd': ['drawline', 'drawopenpath', 'drawclosedpath', 'drawcircle', 'drawrect', 'eraseshape']
                        }
                    )
                ])
            ]),
            # 存储标注器状态
            dcc.Store(id='labeler-store', data=labeler.to_dict()),
        ], fluid=True, style={'padding': '20px'})
        
        # 回调函数 - 处理所有交互
        @app.callback(
            [Output('trading-chart', 'figure'),
             Output('current-mode', 'children'),
             Output('label-stats', 'children'),
             Output('status-message', 'children'),
             Output('labeler-store', 'data')],
            [Input('btn-buy', 'n_clicks'),
             Input('btn-sell', 'n_clicks'),
             Input('btn-delete', 'n_clicks'),
             Input('btn-save', 'n_clicks'),
             Input('btn-load', 'n_clicks'),
             Input('trading-chart', 'clickData')],
            [State('filename-input', 'value'),
             State('labeler-store', 'data')]
        )
        def handle_interactions(buy_clicks, sell_clicks, delete_clicks, 
                              save_clicks, load_clicks, click_data, filename, store_data):
            
            # 从存储恢复标注器状态
            labeler = InteractiveTradingLabeler(data)
            labeler.from_dict(store_data)
            # 重新创建图表
            labeler.fig = labeler.create_interactive_chart()
            
            ctx = callback_context
            if not ctx.triggered:
                return labeler.fig, f"当前模式: {labeler.current_mode}", labeler.get_label_stats(), "就绪", labeler.to_dict()
            
            trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
            status_msg = "就绪"
            
            if trigger_id == 'btn-buy':
                mode_text = labeler.set_mode('buy')
                labeler._update_chart()
                return labeler.fig, mode_text, labeler.get_label_stats(), "切换到买入模式", labeler.to_dict()
                
            elif trigger_id == 'btn-sell':
                mode_text = labeler.set_mode('sell')
                labeler._update_chart()
                return labeler.fig, mode_text, labeler.get_label_stats(), "切换到卖出模式", labeler.to_dict()
                
            elif trigger_id == 'btn-delete':
                mode_text = labeler.set_mode('delete')
                labeler._update_chart()
                return labeler.fig, mode_text, labeler.get_label_stats(), "切换到删除模式", labeler.to_dict()
                
            elif trigger_id == 'btn-save':
                if not filename:
                    filename = 'trading_labels.csv'
                status_msg = labeler.save_labels(filename)
                return labeler.fig, f"当前模式: {labeler.current_mode}", labeler.get_label_stats(), status_msg, labeler.to_dict()
                
            elif trigger_id == 'btn-load':
                if not filename:
                    filename = 'trading_labels.csv'
                status_msg = labeler.load_labels(filename)
                return labeler.fig, f"当前模式: {labeler.current_mode}", labeler.get_label_stats(), status_msg, labeler.to_dict()
                
            elif trigger_id == 'trading-chart' and click_data:
                print(f"接收到点击数据")
                labeler.handle_click(click_data)
                return labeler.fig, f"当前模式: {labeler.current_mode}", labeler.get_label_stats(), "点击已处理", labeler.to_dict()
            
            return labeler.fig, f"当前模式: {labeler.current_mode}", labeler.get_label_stats(), status_msg, labeler.to_dict()
        
        return app
        
    except ImportError as e:
        print(f"Dash导入错误: {e}")
        print("请安装Dash: pip install dash dash-bootstrap-components")
        return None

# 简化版本 - 直接使用Plotly
def create_simple_labeler(data):
    """创建简化版本的标注工具（不需要Dash）"""
    labeler = InteractiveTradingLabeler(data)
    fig = labeler.create_interactive_chart()
    
    # 添加JavaScript回调（在Jupyter Notebook中工作）
    fig.update_layout(
        title='交易信号标注工具 - 点击图表添加标注点<br>在Python控制台使用labeler.set_mode()切换模式'
    )
    
    return labeler, fig

if __name__ == "__main__":
    # 生成示例数据
    dates = pd.date_range(start='2024-01-01', end='2024-01-10', freq='1h')
    np.random.seed(42)  # 固定随机种子以便复现
    
    sample_data = pd.DataFrame({
        'datetime': dates,
        'open': 100 + np.cumsum(np.random.normal(0, 1, len(dates))),
        'high': 100 + np.cumsum(np.random.normal(0, 1, len(dates))) + np.random.uniform(0, 2, len(dates)),
        'low': 100 + np.cumsum(np.random.normal(0, 1, len(dates))) - np.random.uniform(0, 2, len(dates)),
        'close': 100 + np.cumsum(np.random.normal(0, 1.5, len(dates))),
        'volume': np.random.normal(1000, 200, len(dates))
    })
    
    
    
    #own data
    
    file_name = "/home/luke/contract_quant_simulation/total_data_NDays/SPOT/SOL-USDT/1H/2025-11-19.pkl"
    # file_name = "./data/XSHG_5min_600977.csv"
    if file_name[-4:] == ".csv":
        df = pd.read_csv(file_name)
    elif file_name[-4:] == ".pkl":
        with open(file_name, 'rb') as f:  # 必须使用二进制读取模式 'rb'
            raw_data = pickle.load(f)
            expand_raw = []

            for i in range(len(raw_data)-1, -1, -1):
                if len(raw_data[i]) > 7:
                    # print(i)
                    expand_raw.append(raw_data[i][0:7])
                else:
                    expand_raw.append(raw_data[i])
            df = pd.DataFrame(expand_raw, columns=['datetime', 'open', 'high', 'low', 'close', 'volume', 'amount'])
            df['datetime']=df['datetime'].astype(float)
            df['open']=df['open'].astype(float)
            df['high']=df['high'].astype(float)
            df['low']=df['low'].astype(float)
            df['close']=df['close'].astype(float)
            df['volume']=df['volume'].astype(float)
            df['amount']=df['amount'].astype(float)

            dt = pd.to_datetime(df['datetime'], unit='ms')
            formatted = dt.dt.strftime("%Y-%m-%d %H:%M:%S")
            df['datetime'] = formatted
            df = df.iloc[0:240].reset_index()

    sample_data = pd.DataFrame({
        'datetime': df['datetime'],
        'open': df['open'],
        'high': df['high'],
        'low': df['low'],
        'close': df['close'],
        'volume': df['amount']
    })
    
    
    print("选择运行模式:")
    print("1. Dash Web应用 (推荐)")
    print("2. 简单Plotly图表")
    
    choice = input("请输入选择 (1 或 2): ").strip()
    
    if choice == "1":
        # 创建Dash应用
        app = create_dash_app(sample_data)
        if app:
            print("启动Dash应用... 请在浏览器中访问 http://127.0.0.1:8050")
            print("使用说明:")
            print("1. 点击'买入模式'、'卖出模式'或'删除模式'按钮切换模式")
            print("2. 在K线图上点击添加标注点")
            print("3. 使用'保存标注'和'加载标注'按钮管理数据")
            app.run(debug=True, port=8050)
        else:
            print("Dash未安装，使用简单模式")
            labeler, fig = create_simple_labeler(sample_data)
            fig.show()
    else:
        # 简单模式
        labeler, fig = create_simple_labeler(sample_data)
        fig.show()
        
        print("\n=== 使用说明 ===")
        print("在图表上点击可以添加标注点")
        print("在Python控制台中使用以下命令:")
        print("  labeler.set_mode('buy')   # 切换到买入模式")
        print("  labeler.set_mode('sell')  # 切换到卖出模式") 
        print("  labeler.set_mode('delete') # 切换到删除模式")
        print("  labeler.save_labels('my_labels.csv')  # 保存标注")
        print("  labeler.load_labels('my_labels.csv')  # 加载标注")
        print("  labeler.get_label_stats()  # 查看统计")
