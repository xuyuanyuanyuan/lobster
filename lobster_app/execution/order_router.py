"""
order_router.py — 订单路由

功能：
- 验证订单参数
- 转换订单类型（市价/限价）
- 分发到模拟执行器
- 预留真实券商对接接口
"""
import logging
import uuid
from datetime import date, datetime
from typing import Optional

from .execution_schema import (
    OrderRequest,
    ExecutionOutput,
    ExecutionStatus,
    FilledOrder,
)
from .portfolio_manager import PortfolioManager

logger = logging.getLogger(__name__)


class OrderRouter:
    """
    订单路由器
    
    负责：
    - 订单验证
    - 订单转换
    - 执行分发
    - 结果封装
    
    ⚠️ 当前只支持模拟执行，不连接真实券商
    """
    
    def __init__(
        self,
        portfolio_manager: PortfolioManager,
    ):
        """
        初始化订单路由器
        
        Args:
            portfolio_manager: 投资组合管理器
        """
        self.portfolio = portfolio_manager
        
        # 执行模式
        self.execution_mode = "PAPER"  # PAPER / LIVE (仅标记)
        
        logger.info(f"OrderRouter 初始化: 模式={self.execution_mode}")
    
    def route(
        self,
        order: OrderRequest,
        current_price: Optional[float] = None,
    ) -> ExecutionOutput:
        """
        路由订单
        
        Args:
            order: 订单请求
            current_price: 当前市场价格（用于市价单）
            
        Returns:
            执行结果
        """
        logger.info(f"订单路由: {order.action} {order.symbol} x{order.quantity}")
        
        # 1. 验证订单
        validation = self._validate_order(order, current_price)
        if not validation["valid"]:
            return self._reject_order(
                order=order,
                reason=validation["reason"],
            )
        
        # 2. 确定成交价格
        filled_price = self._determine_price(order, current_price)
        
        # 3. 执行订单
        success = self._execute_order(
            order=order,
            filled_price=filled_price,
        )
        
        if success:
            # 4. 构建成交结果
            return self._build_filled_output(order, filled_price)
        else:
            return self._reject_order(
                order=order,
                reason="执行失败",
            )
    
    def _validate_order(
        self,
        order: OrderRequest,
        current_price: Optional[float],
    ) -> dict:
        """
        验证订单
        
        Returns:
            {"valid": bool, "reason": str}
        """
        # 检查数量
        if order.quantity <= 0:
            return {"valid": False, "reason": "数量必须大于0"}
        
        # 检查价格
        if order.order_type == "LIMIT" and order.price is None:
            return {"valid": False, "reason": "限价单必须指定价格"}
        
        # 检查资金（买入时）
        if order.action == "BUY":
            required = order.quantity * (order.price or current_price or 0)
            if required > self.portfolio.cash:
                return {
                    "valid": False,
                    "reason": f"资金不足: 需要 {required:.2f}, 可用 {self.portfolio.cash:.2f}"
                }
        
        # 检查持仓（卖出时）
        if order.action == "SELL":
            pos = self.portfolio.positions.get(order.symbol, {})
            if pos.get("quantity", 0) < order.quantity:
                return {
                    "valid": False,
                    "reason": f"持仓不足: 持有 {pos.get('quantity', 0)}, 需要 {order.quantity}"
                }
        
        return {"valid": True, "reason": ""}
    
    def _determine_price(
        self,
        order: OrderRequest,
        current_price: Optional[float],
    ) -> float:
        """
        确定成交价格
        
        - 市价单: 使用当前市场价格
        - 限价单: 使用指定价格
        """
        if order.order_type == "LIMIT":
            return order.price
        
        # 市价单
        if current_price is not None:
            return current_price
        
        # 如果没有当前价格，使用限价或报错
        if order.price is not None:
            logger.warning(f"无当前价格，使用限价: {order.price}")
            return order.price
        
        # 兜底：使用 0（不应该发生）
        logger.error("无法确定成交价格")
        return 0.0
    
    def _execute_order(
        self,
        order: OrderRequest,
        filled_price: float,
    ) -> bool:
        """
        执行订单
        
        Args:
            order: 订单请求
            filled_price: 成交价格
            
        Returns:
            是否成功
        """
        if order.action == "BUY":
            return self.portfolio.buy(
                symbol=order.symbol,
                quantity=order.quantity,
                price=filled_price,
            )
        else:  # SELL
            return self.portfolio.sell(
                symbol=order.symbol,
                quantity=order.quantity,
                price=filled_price,
            )
    
    def _build_filled_output(
        self,
        order: OrderRequest,
        filled_price: float,
    ) -> ExecutionOutput:
        """构建成交输出"""
        # 成交记录
        filled_order = FilledOrder(
            order_id=str(uuid.uuid4()),
            symbol=order.symbol,
            action=order.action,
            quantity=order.quantity,
            filled_price=filled_price,
            filled_at=datetime.now().isoformat(),
            commission=0.0,  # 模拟盘免手续费
        )
        
        # 更新后的持仓
        updated_positions = []
        for symbol, pos in self.portfolio.positions.items():
            updated_positions.append({
                "symbol": symbol,
                "quantity": pos["quantity"],
                "avg_cost": pos["avg_cost"],
            })
        
        # 账户快照
        summary = self.portfolio.get_account_summary()
        
        return ExecutionOutput(
            execution_id=str(uuid.uuid4()),
            trade_date=order.trade_date,
            symbol=order.symbol,
            action=order.action,
            status=ExecutionStatus(
                status="FILLED",
                filled_quantity=order.quantity,
            ),
            filled_orders=[filled_order],
            updated_positions=updated_positions,
            account_snapshot=summary,
        )
    
    def _reject_order(
        self,
        order: OrderRequest,
        reason: str,
    ) -> ExecutionOutput:
        """构建拒绝输出"""
        logger.warning(f"订单被拒绝: {order.symbol}, 原因: {reason}")
        
        summary = self.portfolio.get_account_summary()
        
        return ExecutionOutput(
            execution_id=str(uuid.uuid4()),
            trade_date=order.trade_date,
            symbol=order.symbol,
            action=order.action,
            status=ExecutionStatus(
                status="REJECTED",
                reject_reason=reason,
            ),
            filled_orders=[],
            updated_positions=[],
            account_snapshot=summary,
        )
    
    # ==================== 预留接口 ====================
    
    def route_to_live(
        self,
        order: OrderRequest,
    ) -> ExecutionOutput:
        """
        路由到真实交易（预留接口）
        
        ⚠️ 警告: 此接口尚未实现，禁止调用
        """
        raise NotImplementedError(
            "真实交易接口尚未实现！"
            "当前仅支持模拟盘执行 (PAPER mode)."
        )
    
    def get_available_brokers(self) -> list[str]:
        """获取可用的券商列表（预留）"""
        return ["PAPER"]  # 当前只有模拟
