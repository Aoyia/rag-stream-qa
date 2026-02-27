在表单初始化的时候，会进行一系列的操作：
表单组件为form-edit.vue

里面在created的时候会执行：

```javascript
    initRule() {
      // 分享表单内需要在查询到分享表单配置后拿到shareToken再加载这些扩展信息，因此增加此配置，分享表单单独加载
      if (!Object.prototype.hasOwnProperty.call(this.$options, 'ruleExpandLoad') || !!this.$options.ruleExpandLoad) {
        this.loadRuleExpandInfo()
      }
      // 表单：业务规则获取员工扩展信息
      this.queryAllExpandInfo().then((resp) => {
        this.usersExpandList = resp.data.map((item) => item.userExpandCode)
      })
      const timer = setTimeout(() => {
        clearTimeout(timer)
        // 表单：业务规则获取部门扩展信息
        this.queryAllDeptExpandInfo().then((resp) => {
          this.deptExpandList = resp.data.map((item) => item.deptExpandCode)
        })
      }, 200)
      this.registerFormContextMethod()
      if (!this.onInitRule) {
        throw new Error(
          `${i18n._t(
            'xDcloudEngine.mixin.needImplement',
            i18n.locale,
            i18n.messages
          )}onInitRule函数${i18n._t('xDcloudEngine.mixin.function', i18n.locale, i18n.messages)}`
        )
      }
      this.onInitRule(this)
    },
    registerFormContextMethod() {
      // 高级版
      // let allComponent = new Map()
      // this.formEngine.formDataControl.componentMap.forEach(function(item) {
      //   allComponent.set(item.uuid, item)
      // })
      // systemComponents().forEach((item) => {
      //   allComponent.set(item.uuid, item)
      // })
      const getComponentValueFunction = {
        name: 'getComponentValue',
        mockFunction: (...args) => {},
        executeFunction: (...args) => {
          args = args || arguments
          if (args[0]) {
            const arr = args[0].split('.')
            if (arr.length > 1) {
              if (this.formData[arr[0]]) {
                const tableInfo = this.ruleTriggerParams.tableInfo
                if (tableInfo) {
                  return this.formData[arr[0]][tableInfo.rowIndex][arr[1]]
                } else {
                  const tableValues = this.formData[arr[0]].map((item) => item[arr[1]])
                  return [...tableValues]
                }
              } else {
                return []
              }
            } else {
              const widget = this.formEngine.formDataControl.componentWithSystemMap.get(arr[0])
              const compConfig = widget
              if (compConfig) {
                if (compConfig.componentType === 'FORM_MONEY_INPUT') {
                  return this.formData[arr[0]]
                    ? Number(this.formData[arr[0]])
                    : this.formData[arr[0]]
                } else if (compConfig.componentType === 'FORM_DEPARTMENT_SELECT') {
                  return (
                    this.formData[arr[0]] && this.formData[arr[0]].map((item) => item.id).join(',')
                  )
                } else if (compConfig.componentType === 'FORM_PEOPLE_SELECT') {
                  return (
                    this.formData[arr[0]] && this.formData[arr[0]].map((item) => item.id).join(',')
                  )
                } else if (compConfig.componentType === 'FORM_DATA_SELECTOR') {
                  return this.formData[arr[0]] && this.formData[arr[0]].id
                } else {
                  return this.formData[arr[0]]
                }
                // else if (compConfig.componentType === 'FORM_SELECT_INPUT') {
                //   return (this.formData[arr[0]] || []).map(id => {
                //     let option = compConfig.chooseOptions.find(item => item.id === id)
                //     return option ? option.label : ''
                //   }).toString()
                // }
              }
            }
          }
          return undefined
        }
      }

      const getComponentFunction = {
        name: 'getComponent',
        mockFunction: (...args) => {},
        executeFunction: (...args) => {
          const formEngine = this.sourceFormEngine || this.formEngine
          const formData =
            (this.sourceFormEngine &&
              this.sourceFormEngine.formDataControl &&
              this.sourceFormEngine.formDataControl.formValue) ||
            this.formData
          args = args || arguments
          const currentRowData =
            args[1] && args[1].ruleContext && args[1].ruleContext.currentRowData
          if (args[0]) {
            let selectComponentValueType
            if (args[0].includes('.name') || args[0].includes('.code')) {
              selectComponentValueType = args[0].substr(-5)
              args[0] = args[0].substring(0, args[0].length - 5)
            }
            // 如果是子表内字段，则uuid用.分隔开因此需要单独取值
            const arr = args[0].split('.')
            let compConfig
            // let allComponent = new Map()
            // this.formEngine.formDataControl.componentMap.forEach(function(item) {
            //   allComponent.set(item.uuid, item)
            // })
            // systemComponents().forEach((item) => {
            //   allComponent.set(item.uuid, item)
            // })
            if (arr.length > 1) {
              // 分隔后长度大于1说明是子表字段因此配置需要传对应列的配置
              const widget = formEngine.formDataControl.componentWithSystemMap.get(arr[1])
              let tableValues
              compConfig = widget
              // 如果是取字段内部的字段值，例如取单选.编码，则需要把组件类型设置为单行输入，取单行输入的取值方式
              const componentType = selectComponentValueType
                ? 'FORM_TEXT_INPUT'
                : compConfig && compConfig.componentType
              // needUseRealComponentType 为是否使用真实的组件类型，例如是取单选.编码这种情况，需要使用FORM_TEXT_INPUT
              const needUseRealComponentType = !selectComponentValueType
              if (currentRowData) {
                tableValues = currentRowData[arr[1]] === 0 ? 0 : currentRowData[arr[1]]
                // 子表逐行校验的时候不要单独处理FORM_SELECT_INPUT
                // if (compConfig.componentType === 'FORM_SELECT_INPUT') {
                //   let chooseOptionItem = compConfig.chooseOptions.find(
                //     (item) => item.id === tableValues[0]
                //   )
                //   return {
                //     ...compConfig,
                //     componentValue: chooseOptionItem ? [chooseOptionItem.label] : []
                //   }
                // } else {
                //   return {
                //     ...compConfig,
                //     componentValue: tableValues
                //   }
                // }
                return {
                  ...compConfig,
                  componentType,
                  needUseRealComponentType,
                  componentValue:
                    getSelectCompNameInRule(widget, tableValues, selectComponentValueType) ||
                    tableValues
                }
              } else {
                if (formData[arr[0]]) {
                  tableValues = formData[arr[0]].map((item) => {
                    return (
                      getSelectCompNameInRule(widget, item[arr[1]], selectComponentValueType) ||
                      item[arr[1]]
                    )
                  })
                } else {
                  return {
                    ...compConfig,
                    componentType,
                    needUseRealComponentType,
                    isInTable: true,
                    componentValue: []
                  }
                }
              }
              return {
                ...compConfig,
                componentType,
                needUseRealComponentType,
                componentValue: Array.isArray(tableValues) ? [...tableValues] : [tableValues]
              }
            } else {
              const widget = formEngine.formDataControl.componentWithSystemMap.get(arr[0])
              let formDataValue = formData[arr[0]]
              compConfig = widget
              const componentType = selectComponentValueType
                ? 'FORM_TEXT_INPUT'
                : compConfig && compConfig.componentType
              // needUseRealComponentType 为是否使用真实的组件类型，例如是取单选.编码这种情况，需要使用FORM_TEXT_INPUT
              const needUseRealComponentType = !selectComponentValueType
              if (compConfig) {
                return {
                  ...compConfig,
                  componentType,
                  needUseRealComponentType,
                  componentValue:
                    getSelectCompNameInRule(widget, formDataValue, selectComponentValueType) ||
                    formDataValue
                }
              }
            }
          }
          return undefined
        }
      }

      const getTableRowIndexFunction = {
        name: 'getTableRowIndex',
        mockFunction: (...args) => {},
        executeFunction: (...args) => {
          args = args || arguments
          const ruleContext = args[0] && args[0].ruleContext
          return ruleContext.currentRowSeq + 1
        }
      }

      const setValueFunction = {
        name: 'xdapsetvalue',
        needComponentConfig: true,
        needYield: true,
        mockFunction: (...args) => {
          Assert.argsLength(args, 2)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 2)
          args = args.map((arg) => {
            return typeof arg === 'object' && typeof arg.next === 'function'
              ? arg.next().value
              : arg
          })
          if (args[1] && typeof args[1] === 'object') {
            // 如果第二个方法是getusers，那么返回的事promise
            if (args[1] instanceof Promise) {
              let ret = []
              args[1]
                .then((res) => {
                  res &&
                    res.data &&
                    res.data.forEach((item) => {
                      ret.push(item.username ? item.username : item.structureName)
                    })
                  args[1] = ret
                  this.$set(this.formData, args[0].uuid, args[1].join())
                })
                .catch((err) => {
                  args[1] = ret
                  this.$set(this.formData, args[0].uuid, args[1].join())
                  console.error(err)
                })
            } else if (args[1].componentType) {
              args[1] = args[1].componentValue
            }
          }
          this.$set(this.formData, args[0].uuid, args[1])
        }
      }

      const getDeptValueFunction = {
        name: 'xdapcuruserdeptvalue',
        needComponentConfig: true,
        needYield: true,
        mockFunction: (...args) => {
          Assert.argsLength(args, 0)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 0)
          const arr = this.formEngine.actionControl.executeActionWithSync(
            GET_CURRENT_DEPTS_ACTION_SYNC
          )
          return arr.map((item) => item.id).toString()
        }
      }

      const getDeptListValueFunction = {
        name: 'xdapuserdeptlistvalue',
        needComponentConfig: true,
        needYield: true,
        mockFunction: (...args) => {
          Assert.argsLength(args, 0)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 0)
          const arr = this.formEngine.actionControl.executeActionWithSync(
            GET_CURRENT_DEPTSLIST_ACTION_SYNC
          )
          return arr.map((item) => item.id)
        }
      }

      const xdapCurUserValueFunction = {
        name: 'xdapcuruservalue',
        needComponentConfig: true,
        needYield: true,
        mockFunction: (...args) => {
          Assert.argsLength(args, 0)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 0)
          const userInfo = this.formEngine.actionControl.executeActionWithSync(
            GET_CURRENT_USER_ACTION_SYNC
          )
          return (userInfo && userInfo.id) || ''
        }
      }

      const getRoleValueFunction = {
        name: 'xdapcuruserrolevalue',
        needComponentConfig: true,
        mockFunction: (...args) => {
          Assert.argsLength(args, 0)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 0)
          const user = this.formEngine.actionControl.executeActionWithSync(
            GET_CURRENT_USER_ACTION_SYNC
          )
          let result
          if (this.formEngine.formDataControl.ctlCurrentRoleList) {
            result = this.formEngine.formDataControl.ctlCurrentRoleList
          } else {
            result = this.formEngine.actionControl.executeActionWithSync('GET_ROLES_BY_ID', {
              id: user.id
            })
            this.formEngine.formDataControl.updateCurrentRoleList(result)
          }
          return result.map((item) => item.id)
        }
      }

      const getUsersByIdFunction = {
        name: 'xdapgetusers',
        mockFunction: (...args) => {
          Assert.argsLength(args, 1)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 1)
          if (!args[0]) {
            return ''
          }
          Assert.isString(args[0])
          if (args[0].trim().length === 0) {
            return ''
          }
          let parmams = args[0].split(',')
          console.log(parmams, 'parmams')
          const result = this.formEngine.actionControl.executeActionWithSync('GET_USERS_BY_ID', {
            data: parmams
          })
          return result
        }
      }
      // zxc
      const getUsersInfoFunction = {
        name: 'xdapgetuserinf',
        mockFunction: (...args) => {
          Assert.argsLength(args, 2)
          // 校验第二个参数
          const type = args[1]
          const types = [
            'NAME',
            'ACCOUNT_NUMBER',
            'TELEPHONE_NUMBER',
            'EMAIL',
            'JOB_NUMBER',
            'ID',
            'SUPERIOR_LEADERSHIP',
            'MAIN_DEPARTMENT',
            'DEPARTMENT',
            'MAIN_DEPARTMENT_CODE',
            'DEPARTMENT_CODE',
            'DEPARTMENT_PATH',
            'MAIN_DEPARTMENT_PATH'
          ]
          if (types.includes(type)) {
            return true
          } else if (this.usersExpandList.includes(type)) {
            return true
          } else throw new Error(`${type} 不符合要求`)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 2)
          if (!args[0]) {
            return
          }
          const userInfo = args[0]
          const type = args[1]
          let users = []
          let params = []
          let tableData = []
          const correspondence = {
            NAME: 'username',
            ACCOUNT_NUMBER: 'account',
            TELEPHONE_NUMBER: 'phone',
            EMAIL: 'email',
            JOB_NUMBER: 'userNumber',
            ID: 'id',
            SUPERIOR_LEADERSHIP: 'managerInformation',
            MAIN_DEPARTMENT: 'mainDepartment',
            DEPARTMENT: 'commonDepartment',
            MAIN_DEPARTMENT_CODE: 'mainDepartment',
            DEPARTMENT_CODE: 'commonDepartment',
            DEPARTMENT_PATH: 'departmentPath',
            MAIN_DEPARTMENT_PATH: 'mainDepartmentPath'
          }
          // 判断静态值人员
          if (typeof userInfo === 'string') {
            params = userInfo.split(',')
          } else {
            const tempUsers = Array.isArray(userInfo) ? userInfo : [userInfo]
            if (tempUsers.length > 0 && tempUsers.some((item) => Array.isArray(item))) {
              // 如果是子表
              let needRequest = false
              tempUsers.forEach((item) => {
                if (item && item.some((item) => !item[correspondence[type]])) {
                  needRequest = true
                }
              })
              if (needRequest) {
                tempUsers.forEach((item) => {
                  if (item) {
                    params = params.concat(item.map((item) => item.id))
                    tableData.push(item.map((item) => item.id))
                  } else {
                    tableData.push([])
                  }
                })
              } else {
                let result = []
                tempUsers.forEach((item) => {
                  if (item) {
                    result.push(item.map((item) => item[correspondence[type]]).join(','))
                  } else {
                    result.push('')
                  }
                })
                return result
              }
            } else {
              if (
                tempUsers.length &&
                (tempUsers.some((i) => i && i[correspondence[type]]) ||
                  (tempUsers[0].apaasUsersExpandStorages &&
                    tempUsers[0].apaasUsersExpandStorages.length &&
                    this.usersExpandList.includes(type)))
              ) {
                // 如果返回的值中包含需要查询的值 则直接return不调用接口
                if (
                  ![
                    'SUPERIOR_LEADERSHIP',
                    'MAIN_DEPARTMENT',
                    'DEPARTMENT',
                    'MAIN_DEPARTMENT_CODE',
                    'DEPARTMENT_CODE'
                  ].includes(type) &&
                  !this.usersExpandList.includes(type)
                ) {
                  return tempUsers.map((i) => i[correspondence[type]]).join(',')
                } else if (type === 'SUPERIOR_LEADERSHIP') {
                  // 上级领导
                  return tempUsers
                    .map((i) => i[correspondence[type]] && i[correspondence[type]].username)
                    .join(',')
                } else if (type === 'MAIN_DEPARTMENT') {
                  // 主部门
                  return tempUsers
                    .map((i) => i[correspondence[type]] && i[correspondence[type]].name)
                    .join(',')
                } else if (type === 'DEPARTMENT') {
                  // 部门
                  return tempUsers
                    .map(
                      (i) =>
                        i[correspondence[type]] && i[correspondence[type]].map((dept) => dept.name)
                    )
                    .join(',')
                } else if (type === 'MAIN_DEPARTMENT_CODE') {
                  // 主部门code
                  return tempUsers
                    .map((i) => i[correspondence[type]] && i[correspondence[type]].departmentCode)
                    .join(',')
                } else if (type === 'DEPARTMENT_CODE') {
                  // 部门code
                  return tempUsers
                    .map(
                      (i) =>
                        i[correspondence[type]] &&
                        i[correspondence[type]].map((code) => code.departmentCode)
                    )
                    .join(',')
                } else if (this.usersExpandList.includes(type)) {
                  // 自定义
                  return tempUsers
                    .map(
                      (i) =>
                        i.apaasUsersExpandStorages &&
                        i.apaasUsersExpandStorages.find((expand) => expand.userExpandCode === type)
                          .content
                    )
                    .join(',')
                }
              } else {
                // 如果是子表,且子表每一行的人员选择都是空,会走到这里
                tempUsers.forEach((item) => {
                  if (item && item.id) {
                    params.push(item.id)
                  }
                })
              }
            }
          }
          const usersData = params.length
            ? this.formEngine.actionControl.executeActionWithSync('GET_USERS_BY_ID_ACTION_SYNC', {
              data: params
            })
            : {}
          users = usersData.data || []
          if (tableData.length > 0) {
            let result = []
            tableData.forEach((row) => {
              if (row.length === 0) {
                result.push('')
              } else {
                let arr = []
                row.forEach((id) => {
                  let user = users.find((item) => item.id === id)
                  arr.push(user[correspondence[type]])
                })
                result.push(arr.join(','))
              }
            })
            return result
          } else {
            if (type === 'NAME') {
              return users.map((item) => item.username).join(',')
            } else if (type === 'ACCOUNT_NUMBER') {
              return users.map((item) => item.account).join(',')
            } else if (type === 'TELEPHONE_NUMBER') {
              return users.map((item) => item.phone).join(',')
            } else if (type === 'EMAIL') {
              return users.map((item) => item.email).join(',')
            } else if (type === 'JOB_NUMBER') {
              return users.map((item) => item.userNumber).join(',')
            } else if (type === 'SUPERIOR_LEADERSHIP') {
              return users
                .map((item) => item.managerInformation && item.managerInformation.username)
                .join(',')
            } else if (type === 'MAIN_DEPARTMENT') {
              return users.map((item) => item.mainDepartment && item.mainDepartment.name).join(',')
            } else if (type === 'DEPARTMENT') {
              return users
                .map(
                  (item) => item.commonDepartment && item.commonDepartment.map((dept) => dept.name)
                )
                .join(',')
            } else if (type === 'MAIN_DEPARTMENT_CODE') {
              return users
                .map((item) => item.mainDepartment && item.mainDepartment.departmentCode)
                .join(',')
            } else if (type === 'DEPARTMENT_CODE') {
              return users
                .map(
                  (item) =>
                    item.commonDepartment &&
                    item.commonDepartment.map((code) => code.departmentCode)
                )
                .join(',')
            } else if (type === 'DEPARTMENT_PATH') {
              return users
                .map(
                  (item) =>
                    item.commonDepartment && item.commonDepartment.map((dept) => dept.structureName)
                )
                .join(',')
            } else if (type === 'MAIN_DEPARTMENT_PATH') {
              return users
                .map((item) => item.mainDepartment && item.mainDepartment.structureName)
                .join(',')
            } else if (this.usersExpandList.includes(type)) {
              // 自定义
              return users
                .map(
                  (i) =>
                    i.apaasUsersExpandStorages &&
                    i.apaasUsersExpandStorages.find((expand) => expand.userExpandCode === type)
                      .content
                )
                .join(',')
            } else return users.map((item) => item.id).join(',')
          }
        }
      }
      const getDeptsByIdFunction = {
        name: 'xdapgetdepts',
        mockFunction: (...args) => {
          Assert.argsLength(args, 1)
          return []
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 1)
          if (!args[0]) {
            return
          }
          Assert.isString(args[0])
          if (args[0].trim().length === 0) {
            return
          }
          let parmams = args[0].split(',')
          const result = this.formEngine.actionControl.executeActionWithSync('GET_DEPTS_BY_ID', {
            data: parmams
          })
          return result
        }
      }

      const getUserIdentityValueFunction = {
        name: 'xdapgetuseridentity',
        mockFunction: (...args) => {
          Assert.argsLength(args, 1)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 1)
          if (!args[0]) {
            return
          }
          Assert.isString(args[0])
          if (args[0].trim().length === 0) {
            return
          }
          let params = args[0].split(',')
          const result = this.formEngine.actionControl.executeActionWithSync(
            'GET_IDENTITY_BY_CODE',
            {
              data: params
            }
          )
          if (result.data && result.data.userIdentities && result.data.userIdentities.length) {
            let strArr = []
            result.data.userIdentities.forEach((item) => {
              strArr.push(item.displayData)
            })
            return strArr.join(',')
          } else {
            return ''
          }
        }
      }
      // 通过账号、电话、邮箱或工号获取用户函数
      const getUsersInfoByNumFunction = {
        name: 'xdapgetinfusers',
        // 校验函数
        mockFunction: (...args) => {
          Assert.argsLength(args, 2)
          // 校验第一个参数
          const type = args[0]
          const types = ['ACCOUNT_NUMBER', 'TELEPHONE_NUMBER', 'EMAIL', 'JOB_NUMBER']
          if (types.includes(type)) {
            return true
          } else throw new Error(`${type} 不符合要求`)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 2)
          if (!args[0]) {
            return
          }
          let params = []
          params[0] = args[0]
          let inpValue = args[1]
          if (inpValue || inpValue === 0) {
            // 判断是否是子表
            if (Array.isArray(inpValue)) {
              if (inpValue.length > 0) {
                inpValue.forEach((item, index) => {
                  // 对象类型直接转为空字符串,不进行计算
                  if ((!item && item !== 0) || typeof item === 'object') {
                    inpValue[index] = ''
                  } else {
                    inpValue[index] = item.toString()
                  }
                })
                params[1] = inpValue
              }
            } else {
              // 不是子表
              params[1] = typeof inpValue === 'object' ? [''] : [inpValue.toString()]
            }
            // 如果有第二个参数则调用接口
            if (params[1]) {
              let usersData = []
              try {
                usersData = this.formEngine.actionControl.executeActionWithSync(
                  'GET_USERS_BY_FUNCTYPE',
                  {
                    data: params
                  }
                )
              } catch (err) {
                console.error(err)
              }
              // 判断是否是子表
              if (Array.isArray(args[1])) {
                return usersData.map((item) => {
                  return item.id ? item : null
                })
              } else {
                return usersData[0] && usersData[0].id ? usersData[0] : null
              }
            }
          }
        }
      }
      const getDeptInfoFunction = {
        name: 'xdapgetdeptinf',
        mockFunction: (...args) => {
          Assert.argsLength(args, 2)
          // 校验第二个参数
          const type = args[1]
          // 部门选择组件标准字段
          const types = ['DEPT_CODE', 'DEPT_NAME', 'HIGHER_DEPT', 'DEPT_MANAGER', 'LOW_DEPT']
          if (types.includes(type)) {
            return true
          } else if (this.deptExpandList.includes(type)) {
            // 扩展字段
            return true
          } else throw new Error(`${type} 不符合要求`)
        },
        executeFunction: (...args) => {
          Assert.argsLength(args, 2)
          if (!args[0]) {
            return
          }
          const deptInfo = args[0]
          const type = args[1]
          let depts = []
          let params = []
          let tableData = []
          const correspondence = {
            DEPT_CODE: 'departmentCode',
            DEPT_NAME: 'structureName',
            HIGHER_DEPT: 'parentDeptId',
            DEPT_MANAGER: 'manager',
            LOW_DEPT: 'sonDeptId'
          }
          // 判断静态值人员
          if (typeof deptInfo === 'string') {
            params = deptInfo.split(',')
          } else {
            const tempDept = Array.isArray(deptInfo) ? deptInfo : [deptInfo]
            if (tempDept.length > 0 && tempDept.some((item) => Array.isArray(item))) {
              // 如果是子表
              let needRequest = false
              tempDept.forEach((item) => {
                if (item && item.some((item) => !item[correspondence[type]])) {
                  needRequest = true
                }
              })
              if (needRequest) {
                tempDept.forEach((item) => {
                  // 子表里拓展信息
                  if (item) {
                    params = params.concat(item.map((item) => item.id))
                    tableData.push(item.map((item) => item.id))
                  } else {
                    tableData.push([])
                  }
                })
              } else {
                // 子表里基础字段
                let result = []
                tempDept.forEach((item) => {
                  if (item) {
                    result.push(item.map((item) => item[correspondence[type]]).join(','))
                  } else {
                    result.push('')
                  }
                })
                return result
              }
            } else {
              if (
                tempDept.length &&
                tempDept.some((i) => i && i[correspondence[type]]) &&
                tempDept[0].apaasDeptExpandStorages &&
                tempDept[0].apaasDeptExpandStorages.length &&
                this.deptExpandList.includes(type)
              ) {
                // 如果返回的值中包含需要查询的值 则直接return不调用接口
                if (!this.deptExpandList.includes(type)) {
                  return tempDept.map((i) => i[correspondence[type]]).join(',')
                } else {
                  // 自定义
                  return tempDept
                    .map((i) => {
                      let expandTemp =
                        i.apaasDeptExpandStorages &&
                        i.apaasDeptExpandStorages.find((expand) => expand.deptExpandCode === type)
                      return expandTemp && expandTemp.content
                    })
                    .join(',')
                }
              } else {
                // 返回值没有查询值时，调接口传参
                tempDept.forEach((item) => {
                  if (item && item.id) {
                    params.push(item.id)
                  }
                })
              }
            }
          }
          const deptData = params.length
            ? this.formEngine.actionControl.executeActionWithSync('GET_DEPT_BY_ID_ACTION_SYNC', {
              data: {
                params: params,
                type: type
              }
            })
            : {}
          depts = deptData.data || []
          if (tableData.length > 0) {
            let result = []
            tableData.forEach((row) => {
              if (row.length === 0) {
                result.push('')
              } else {
                let arr = []
                row.forEach((id) => {
                  let dept = depts.find((item) => item.id === id)
                  if (this.deptExpandList.includes(type)) {
                    arr.push([dept.deptExpandStorage.content])
                  } else if (type === 'HIGHER_DEPT') {
                    arr.push(depts.map((item) => item.id))
                  } else if (type === 'LOW_DEPT') {
                    arr.push(depts.map((item) => item.id))
                  } else {
                    arr.push(dept[correspondence[type]])
                  }
                })
                result.push(arr.join(','))
              }
            })
            return result
          } else {
            if (type === 'DEPT_CODE') {
              return depts.map((item) => item.departmentCode).join(',')
            } else if (type === 'DEPT_NAME') {
              return depts.map((item) => item.name).join(',')
            } else if (type === 'HIGHER_DEPT') {
              return depts.map((item) => item.id).join(',')
            } else if (type === 'DEPT_MANAGER') {
              return depts.map((item) => item.manager).join(',')
            } else if (type === 'LOW_DEPT') {
              return depts.map((item) => item.id).join(',')
            } else if (this.deptExpandList.includes(type)) {
              // 自定义
              return depts
                .map((i) => {
                  return i.deptExpandStorage && i.deptExpandStorage.content
                })
                .join(',')
            } else return depts.map((item) => item.id).join(',')
          }
        }
      }
      const getdeptUserListFunction = {
        name: 'xdapgetdeptuserlist',
        mockFunction: (...args) => {
          Assert.argsLength(args, 2)
          // 校验参数
          const type = args[1]
          const arg1 = args[0]
          // 判断是否是布尔值
          if (typeof type === 'boolean' && !!arg1) {
            return true
          } else throw new Error(`${type} 不符合要求`)
        },
        // 执行函数
        executeFunction: (...args) => {
          Assert.argsLength(args, 2)
          if (!args[0]) {
            return
          }
          const deptIds = args[0]
          const type = args[1]
          let users = []
          let params = []
          let tableData = []
          // 判断静态值
          if (typeof deptIds === 'string') {
            params = deptIds.split(',')
          } else {
            const tempDepts = Array.isArray(deptIds) ? deptIds : [deptIds]
            // 是子表
            if (tempDepts.length > 0 && tempDepts.some((item) => Array.isArray(item))) {
              tempDepts.forEach((item) => {
                if (item) {
                  params = params.concat(item.map((item) => item.id))
                  tableData.push(item.map((item) => item.id))
                } else {
                  // 子表空白行
                  tableData.push([])
                }
              })
            } else {
              // 不是子表
              tempDepts.forEach((item) => {
                if (item && item.id) {
                  params.push(item.id)
                }
              })
            }
          }
          const usersData = params.length
            ? this.formEngine.actionControl.executeActionWithSync(
              'GET_DEPTS_USER_LIST_ACTION_SYNC',
              {
                data: {
                  params: params,
                  type: type
                }
              }
            )
            : {}
          users = usersData.data || []
          if (tableData.length > 0) {
            let result = []
            // 子表里空白行
            tableData.forEach((row) => {
              if (row.length === 0) {
                result.push('')
              } else {
                let arr = []
                row.forEach(() => {
                  let user = users.map((item) => item.id).join(',')
                  arr.push(user)
                })
                result.push(arr.join(','))
              }
            })
            return result
          } else return users.map((item) => item.id).join(',')
        }
      }
      // 通过部门编码或名称对部门进行赋值
      const getDeptsInfoFunction = {
        name: 'xdapgetinfdepts',
        // 校验函数
        mockFunction: (...args) => {
          Assert.argsLength(args, 2)
          // 校验第一个参数
          const type = args[0]
          const types = ['DEPT_CODE', 'DEPT_NAME']
          if (types.includes(type)) {
            return true
          } else throw new Error(`${type} 不符合要求`)
        },
        // 执行函数，调用接口
        executeFunction: (...args) => {
          Assert.argsLength(args, 2)
          if (!args[1]) {
            return
          }
          Assert.isString(args[0])
          if (args[0].trim().length === 0) {
            return
          }
          let parmams = []
          parmams[0] = args[0]
          let inpValue = args[1]
          if (args[1]) {
            // 判断是否是子表
            if (Array.isArray(args[1])) {
              if (inpValue.length > 0) {
                inpValue.forEach((item, index) => {
                  // 直接return不进行计算
                  if (!item || item === 0 || typeof item === 'object') {
                  } else {
                    inpValue[index] = item
                    parmams[1] = inpValue
                  }
                })
              } else {
                return
              }
            } else {
              parmams[1] = args[1].toString().includes(',')
                ? args[1].split(',')
                : [args[1].toString()]
              parmams[1].forEach((item, index) => {
                parmams[1][index] = item.trim()
              })
            }
            // 如果有第二个参数则调用此接口
            if (parmams[1]) {
              const result = this.formEngine.actionControl.executeActionWithSync(
                'GET_DEPTS_BY_FUNCTYPE',
                {
                  data: parmams
                }
              )
              // 判断是否是子表
              if (result.data) {
                return result.data.map((item) => item)
              }
            }
          }
        }
      }
      // zxc
      RuleEngine.getInstance().registerContextMethod(
        getUsersInfoFunction.name,
        getUsersInfoFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getUsersByIdFunction.name,
        getUsersByIdFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getDeptsByIdFunction.name,
        getDeptsByIdFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getComponentValueFunction.name,
        getComponentValueFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getComponentFunction.name,
        getComponentFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getTableRowIndexFunction.name,
        getTableRowIndexFunction
      )
      RuleEngine.getInstance().registerContextMethod(setValueFunction.name, setValueFunction)
      RuleEngine.getInstance().registerContextMethod(
        getDeptValueFunction.name,
        getDeptValueFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getDeptListValueFunction.name,
        getDeptListValueFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        xdapCurUserValueFunction.name,
        xdapCurUserValueFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getRoleValueFunction.name,
        getRoleValueFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getUserIdentityValueFunction.name,
        getUserIdentityValueFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getUsersInfoByNumFunction.name,
        getUsersInfoByNumFunction
      )
      RuleEngine.getInstance().registerContextMethod(getDeptInfoFunction.name, getDeptInfoFunction)
      RuleEngine.getInstance().registerContextMethod(
        getDeptsInfoFunction.name,
        getDeptsInfoFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getdeptUserListFunction.name,
        getdeptUserListFunction
      )

      const ruleEngine = this.formEngine.ruleControl.ruleEngine
      ruleEngine.registerContextMethod(getComponentValueFunction.name, getComponentValueFunction)
      ruleEngine.registerContextMethod(getComponentFunction.name, getComponentFunction)
      ruleEngine.registerContextMethod(getTableRowIndexFunction.name, getTableRowIndexFunction)
      ruleEngine.registerContextMethod(setValueFunction.name, setValueFunction)
      ruleEngine.registerContextMethod(getDeptValueFunction.name, getDeptValueFunction)
      ruleEngine.registerContextMethod(getDeptListValueFunction.name, getDeptListValueFunction)
      ruleEngine.registerContextMethod(xdapCurUserValueFunction.name, xdapCurUserValueFunction)
      ruleEngine.registerContextMethod(getRoleValueFunction.name, getRoleValueFunction)
      ruleEngine.registerContextMethod(getUsersByIdFunction.name, getUsersByIdFunction)
      ruleEngine.registerContextMethod(getDeptsByIdFunction.name, getDeptsByIdFunction)
      ruleEngine.registerContextMethod(
        getUserIdentityValueFunction.name,
        getUserIdentityValueFunction
      )
      // zxc
      ruleEngine.registerContextMethod(getUsersInfoFunction.name, getUsersInfoFunction)
      ruleEngine.registerContextMethod(getUsersInfoByNumFunction.name, getUsersInfoByNumFunction)
      ruleEngine.registerContextMethod(getdeptUserListFunction.name, getdeptUserListFunction)
      ruleEngine.registerContextMethod(getDeptInfoFunction.name, getDeptInfoFunction)
      ruleEngine.registerContextMethod(getDeptsInfoFunction.name, getDeptsInfoFunction)
      const dayjsFunction = {
        name: 'dayjs',
        mockFunction: (...args) => {},
        executeFunction: (...args) => {
          return this.$dayjs(args[0])
        }
      }
      // const timeStampFunction = {
      //   name: 'xdaptimestamp',
      //   mockFunction: (...args) => {
      //     Assert.argsLength(args, 0)
      //   },
      //   executeFunction: (...args) => {
      //     // 表单环境只需要一个第一次计算的时间戳，后续再计算也只拿这个
      //     if (!this.formEngine.engineContext.instance.timeStamp) {
      //       this.formEngine.engineContext.instance.timeStamp = Date.now()
      //     }
      //     return this.formEngine.engineContext.instance.timeStamp
      //   }
      // }
      // ruleEngine.registerContextMethod(timeStampFunction.name, timeStampFunction)
      const getCurrentDeptFunction = {
        name: 'getCurrentDept',
        mockFunction: (...args) => {},
        executeFunction: (...args) => {
          const arr = this.formEngine.actionControl.executeActionWithSync(
            GET_CURRENT_DEPTS_ACTION_SYNC
          )
          return arr.map((item) => item.id).toString()
        }
      }
      SimpleRuleEngine.registerContextMethod(getCurrentDeptFunction.name, getCurrentDeptFunction)
      const getCurrentDeptListFunction = {
        name: 'getCurrentDeptList',
        mockFunction: (...args) => {},
        executeFunction: (...args) => {
          const arr = this.formEngine.actionControl.executeActionWithSync(
            GET_CURRENT_DEPTSLIST_ACTION_SYNC
          )
          return arr.map((item) => item.id).toString()
        }
      }
      SimpleRuleEngine.registerContextMethod(
        getCurrentDeptListFunction.name,
        getCurrentDeptListFunction
      )
      const getCurrentUserFunction = {
        name: 'getCurrentUser',
        mockFunction: (...args) => {},
        executeFunction: (...args) => {
          const userInfo = this.formEngine.actionControl.executeActionWithSync(
            GET_CURRENT_USER_ACTION_SYNC
          )
          return (userInfo && userInfo.id) || ''
        }
      }

      const simpleRuleEngine = this.formEngine.ruleControl.simpleRuleEngine
      // 简易版
      simpleRuleEngine.registerContextMethod(
        getComponentValueFunction.name,
        getComponentValueFunction
      )
      simpleRuleEngine.registerContextMethod(getComponentFunction.name, getComponentFunction)
      simpleRuleEngine.registerContextMethod(dayjsFunction.name, dayjsFunction)
      simpleRuleEngine.registerContextMethod(getCurrentDeptFunction.name, getCurrentDeptFunction)
      simpleRuleEngine.registerContextMethod(getCurrentUserFunction.name, getCurrentUserFunction)

      RuleEngine.getInstance().registerContextMethod(
        getComponentValueFunction.name,
        getComponentValueFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getComponentFunction.name,
        getComponentFunction
      )
      // RuleEngine.getInstance().registerContextMethod(timeStampFunction.name, timeStampFunction)
      RuleEngine.getInstance().registerContextMethod(dayjsFunction.name, dayjsFunction)
      RuleEngine.getInstance().registerContextMethod(
        getCurrentDeptFunction.name,
        getCurrentDeptFunction
      )
      RuleEngine.getInstance().registerContextMethod(
        getCurrentUserFunction.name,
        getCurrentUserFunction
      )
    },
        unregisterFormContextMethod() {
      const functionNameList = [
        'xdapgetuserinf',
        'xdapgetusers',
        'xdapgetdepts',
        'getComponentValue',
        'getComponent',
        'getTableRowIndex',
        'xdapsetvalue',
        'xdapuserdeptlistvalue',
        'xdapcuruservalue',
        'xdapcuruserrolevalue',
        'getCurrentDept',
        'getCurrentDeptList',
        'dayjs',
        'getCurrentUser',
        'xdapgetuseridentity',
        'xdapgetinfusers',
        'xdapgetdeptuserlist',
        'xdapgetdeptinf',
        'xdapcuruserdeptvalue',
        'xdapgetinfdepts'
      ]
      functionNameList.forEach((functionName) => {
        RuleEngine.getInstance().unRegisterContextMethod(functionName)
        SimpleRuleEngine.unRegisterContextMethod &&
          SimpleRuleEngine.unRegisterContextMethod(functionName)

        const ruleEngine = this.formEngine.ruleControl.ruleEngine
        ruleEngine.unRegisterContextMethod(functionName)

        const simpleRuleEngine = this.formEngine.ruleControl.simpleRuleEngine
        SimpleRuleEngine.unRegisterContextMethod &&
          simpleRuleEngine.unRegisterContextMethod(functionName)
      })
    },
    
```

初始化好了之后会在，表单数据配置完成后，初始化好表单按钮，表单数据加载完成后

通过  vm.formEngine.ruleControl.executeRule() 去执行规则

ruleControl的执行逻辑函数为：

规则数据的执行在之前是全量执行，也就是整一个表单的规则都进行执行

现在优化为了

1. 只执行数据变动的字段 相关联的规则
  
后续执行细节包括不断完善代码逻辑，并在流程图中进行详细说明

****

# executeRuleFunction 执行时序图

分析完`executeRuleFunction`方法后，我创建了下面的时序图来说明它的执行流程。这个方法处理表单规则引擎的核心逻辑，根据您提供的参数，下面是它的执行顺序:

```mermaid
sequenceDiagram
    participant User as 用户
    participant RuleControl as RuleControl类
    participant RuleEngine as RuleEngine规则引擎
    participant SimpleRuleEngine as SimpleRuleEngine规则引擎
    participant Vue as Vue响应式系统
    participant ComponentConfig as 组件配置

    User->>RuleControl: executeRuleFunction(formRule, excludeTypes)
    RuleControl->>RuleControl: 初始化runtimeValueChangeCompSet = new Set()
    RuleControl->>RuleControl: 设置calcCount = 1
    RuleControl->>RuleControl: 生成ruleUUid = guid()
    RuleControl->>RuleControl: 设置formEngine.ruleRunningMap.set(ruleUUid)
    
    loop calcCount次循环
        loop 遍历formRule中的每个组件UUID (uuid)
            RuleControl->>RuleControl: 从所有组件中获取componentConfig
            alt 组件配置存在
                loop 遍历组件的每种规则类型 (type)
                    alt type不是defaultValue且不在excludeTypes中
                        loop 遍历每个规则配置 (ruleConfig)
                            alt ruleConfig.ruleType === 'advanced'
                                RuleControl->>RuleEngine: executeRule(rule)
                                RuleEngine-->>RuleControl: 返回规则执行结果
                                alt result为数组且都是布尔值
                                    RuleControl->>Vue: 更新组件的ruleResultList
                                end
                                alt type是赋值相关类型 (calc/text/textarea/money/number/date/virtual)
                                    RuleControl->>RuleControl: setComponentValue(compConfig, result, type)
                                else type是日期限制类型 (commenceTime/terminationTime)
                                    RuleControl->>Vue: 设置时间限制
                                end
                            else ruleConfig.ruleType === 'simple'
                                RuleControl->>SimpleRuleEngine: executeRule(ruleConfig.simpleRuleConfig)
                                SimpleRuleEngine-->>RuleControl: 返回规则执行结果
                            end
                            
                            alt result=true且类型为hidden/readOnly/required
                                alt 组件在子表中且有ruleResultList
                                    RuleControl->>Vue: 更新子表组件的状态规则结果
                                else
                                    RuleControl->>Vue: 直接更新组件配置中的显示/隐藏属性
                                end
                            end
                        end
                    end
                end
                
                alt 组件有ruleResultList且长度>0
                    RuleControl->>RuleControl: 整理子表组件的逐行计算结果
                    RuleControl->>Vue: 设置compConfig.ruleResultLists和ruleResult
                end
            end
        end
        
        alt runtimeValueChangeCompSet.size > 0
            RuleControl->>RuleControl: 构建新的formRule用于下轮计算
            RuleControl->>RuleControl: calcCount++
        else
            RuleControl->>RuleControl: 跳出循环
        end
    end
    
    RuleControl->>RuleControl: runtimeValueChangeCompSet.clear()
    RuleControl->>RuleControl: formEngine.ruleRunningMap.delete(ruleUUid)
    RuleControl-->>User: 规则执行完成
```

## 执行流程说明

1. **初始化**：
   - 创建变更组件集合`runtimeValueChangeCompSet`
   - 设置初始计算次数`calcCount = 1`
   - 生成唯一的规则执行ID`ruleUUid`
   - 将规则执行ID添加到规则运行映射表

2. **主循环处理**：
   - 处理表单中每个组件的规则
   - 根据组件类型和规则类型执行不同逻辑
   - 处理子表内的逐行计算规则

3. **规则执行**：
   - 高级规则(`advanced`)通过`RuleEngine`执行
   - 简单规则(`simple`)通过`SimpleRuleEngine`执行
   - 执行结果应用到对应的组件配置中

4. **循环依赖处理**：
   - 如果有组件值发生变化（`runtimeValueChangeCompSet`不为空）
   - 重新构建需要计算的规则集合
   - 增加计算次数，进行下一轮计算
   - 最多循环27次，防止死循环

5. **完成清理**：
   - 清空变更组件集合
   - 从规则运行映射表中删除当前规则执行ID

这个时序图展示了`executeRuleFunction`方法如何处理表单规则，包括规则的执行、依赖处理以及对表单组件状态的更新。


```mermaid
sequenceDiagram
    participant User
    participant VueInstance
    participant Observer
    participant Compiler
    participant Watcher
    participant VirtualDOM
    participant RealDOM

    User->>VueInstance: new Vue(options)
    activate VueInstance

    VueInstance->>VueInstance: 初始化生命周期/事件/渲染器等
    VueInstance->>Observer: 对data进行响应式处理
    activate Observer
    Observer-->>VueInstance: 数据getter/setter已劫持
    deactivate Observer

    VueInstance->>Compiler: 编译模板
    activate Compiler
    Compiler->>Compiler: parse模板生成AST
    Compiler->>Compiler: optimize静态节点
    Compiler->>Compiler: generate渲染函数
    Compiler-->>VueInstance: 返回render函数
    deactivate Compiler

    VueInstance->>VirtualDOM: 执行render函数
    activate VirtualDOM
    VirtualDOM-->>VueInstance: 生成VNode树
    deactivate VirtualDOM

    VueInstance->>RealDOM: $mount挂载
    activate RealDOM
    RealDOM->>RealDOM: 创建真实DOM节点
    RealDOM-->>User: 页面首次渲染完成
    deactivate RealDOM

    VueInstance->>Watcher: 创建渲染Watcher
    activate Watcher
    Watcher->>Observer: 收集依赖(触发getter)
    Observer-->>Watcher: 添加依赖关系
    deactivate Watcher

    loop 数据更新循环
        User->>VueInstance: 修改数据(vm.dataProp = value)
        VueInstance->>Observer: 触发setter
        activate Observer
        Observer->>Watcher: notify数据变更
        deactivate Observer

        activate Watcher
        Watcher->>VirtualDOM: 重新执行render函数
        VirtualDOM-->>Watcher: 生成新VNode
        Watcher->>VirtualDOM: diff新旧VNode
        VirtualDOM-->>Watcher: 差异结果
        Watcher->>RealDOM: 应用更新
        RealDOM-->>User: 页面更新完成
        deactivate Watcher
    end

    deactivate VueInstance
```