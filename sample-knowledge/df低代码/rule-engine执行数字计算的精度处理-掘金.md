# 低代码公式配置数字计算精度处理记录

在低代码平台中，会涉及到用户自定义一个公式，该公式的运算结果即为字段的数据，如下：



JavaScript 中浮点数计算存在精度问题，这是由于 JavaScript 使用 IEEE 754 标准的双精度浮点数表示法导致的。例如：

```javascript
0.1 + 0.2 // 结果为 0.30000000000000004 而不是预期的 0.3
```

这种精度问题在用户使用公式规则配置为字段的数据时，比如求或者大金额利息计算等等。需要进行大量业务数据计算、类似于Excel的计算场景下尤为关键，可能导致计算结果不准确，进而影响表单数据判断的正确性。同时，规则引擎还需要支持用户自定义的一些计算逻辑，那么解决这个隐形的精度问题就变得必要了，客户可不会管js底层的精度问题

## 方案

RuleEngine 采用了以下解决方案：

1. 设计 `OpteratorWrapperData` 类封装数值操作
2. 使用 `BigNumber` 库处理精度计算
3. 实现各种操作符的重载方法（如 `__add__`, `__sub__` 等）
4. 支持标量与数组的混合运算
5. 提供 NaN 检测和值格式化处理

## 实现细节

### 核心数值计算方法

```javascript
computeNumber(a, type, b) {
  let result = 0;
  const bigNumberA = new BigNumber(a)
  switch (type) {
      case "+": result = bigNumberA.plus(b); break;
      case "-": result = bigNumberA.minus(b); break;
      case "*": result = bigNumberA.multipliedBy(b); break;
      case "/": result = bigNumberA.div(b); break;
  }
  return result.valueOf()
}
```

### 加法运算实现

```javascript
__add__(other) {
  if (Array.isArray(this.valueOfNumber()) && Array.isArray(other.valueOfNumber())) {
    // 处理两个数组相加
    // ...
  } else if (Array.isArray(this.valueOfNumber())) {
    // 处理数组与标量相加
    // ...
  } else if (Array.isArray(other.valueOfNumber())) {
    // 处理标量与数组相加
    // ...
  } else {
    // 处理两个标量相加
    return new OpteratorWrapperData(this.computeNumber(this.valueOfNumber(), '+', other.valueOfNumber()));
  }
}
```

### 值处理与转换

```javascript
valueOfNumber() {
  let value = this.formatValue();
  if (!value && value !== false) {
    return 0;
  } else if (Array.isArray(value)) {
    return value
  } else if (this.__isNaN__(value)) {
    return value;
  } else {
    const reg = /^-?(0|[1-9][0-9]*)(\\.[0-9]+)?$/
    if (reg.test(value)) {
      return parseFloat(Number.parseFloat(value).toFixed(15));
    } else {
      return value
    }
  }
}
```

## 最终效果

1. **精确的浮点数计算**：使用 BigNumber 库确保 `0.1 + 0.2 = 0.3`
2. **支持混合数据类型**：可以处理标量与数组的混合运算
3. **健壮的异常处理**：对 NaN 情况进行检测和处理
4. **完整的运算支持**：包括算术运算、比较运算和逻辑运算
5. **值类型的一致性**：通过格式化机制确保值的一致处理

## 优化方向

1. **性能优化**：BigNumber 库虽然精确但可能影响性能，可考虑在非关键精度计算中使用原生运算
2. **缓存计算结果**：对于频繁使用的相同计算，实现结果缓存
3. **内存优化**：对于大型数组计算，考虑流式处理避免内存占用过高
4. **扩展数学函数**：增加更多数学函数支持，如三角函数、指数函数等
5. **精度控制参数**：允许用户指定所需精度，在精度和性能间取得平衡

这种设计不仅解决了 JavaScript 数值计算的固有问题，也为规则引擎提供了强大灵活的数值处理能力，确保在各种复杂场景下都能得到准确的计算结果。

祝您编码愉快，算无遗策！🎉
