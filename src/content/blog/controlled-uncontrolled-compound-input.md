---
title: 'Base UI는 컴파운드 컴포넌트와 제어·비제어 입력을 어떻게 연결할까'
description: 'Base UI의 Field.Root, Field.Control, Field.Error를 따라가며 컴파운드 구조와 제어·비제어 입력이 같은 검증 결과를 공유하는 구현을 살펴봅니다.'
pubDate: '2026-11-17'
category: 'tech'
tags: ['React', 'Base UI', 'Design System', 'Compound Components']
draft: false
---

입력 컴포넌트를 만들다 보면 두 가지 요구를 만나게 됩니다. 화면마다 라벨과 오류 메시지의 배치가 달라지고, 어떤 화면에서는 입력값을 부모가 관리해야 하지만 다른 화면에서는 제출할 때 읽는 것으로 충분합니다.

Base UI의 Field는 라벨·입력창·오류 메시지를 각각 배치하게 하고, 같은 입력창에 `value`와 `defaultValue`를 지원합니다. 이 글에서는 Base UI v1.9.0의 구현을 따라가며, 나누어 놓은 컴포넌트들이 두 입력 방식에서 어떻게 함께 동작하는지 살펴보겠습니다.

## 같은 입력창을 여러 화면에서 사용하려면

닉네임을 입력하고 제출하는 폼을 생각해 보겠습니다. 제출 전까지 다른 곳에서 닉네임을 사용하지 않는다면, 초기값만 지정하고 현재 값은 입력창에 맡길 수 있습니다. **비제어 입력**(uncontrolled input)은 이렇게 DOM이 현재 값을 유지하는 방식입니다.

그런데 입력 중인 닉네임을 프로필 미리보기에도 보여 줘야 한다면 부모가 현재 값을 알아야 합니다. 추천 닉네임 버튼까지 있다면 부모에서 입력값을 바꿀 수도 있어야 합니다. 이때는 부모의 state를 `value`로 전달하는 **제어 입력**(controlled input)이 어울립니다. 입력창에 표시할 값을 부모가 결정하기 때문입니다.

제어 입력만 제공하면 제출할 때만 값이 필요한 화면에서도 state와 변경 핸들러를 작성해야 합니다. 비제어 입력만 제공하면 미리보기나 추천 버튼을 만들 때 값을 읽고 DOM과 맞추는 일을 사용하는 쪽에서 처리해야 합니다. 두 방식을 지원하면 화면에 필요한 만큼 부모가 값을 관리할 수 있습니다.

배치도 마찬가지입니다. 닉네임 라벨 옆에 ‘공개 프로필에 표시됩니다’라는 안내를 넣으려 할 때, 라이브러리에 새로운 배치 prop을 추가하기보다 필요한 요소를 직접 조합할 수 있으면 편리합니다.

```tsx
import { Field } from '@base-ui/react/field';

<Field.Root name="nickname" validationMode="onChange">
  <div className="label-row">
    <Field.Label>닉네임</Field.Label>
    <span>공개 프로필에 표시됩니다</span>
  </div>
  <Field.Control required defaultValue="자몽" />
  <Field.Error match="valueMissing">닉네임을 입력해 주세요.</Field.Error>
</Field.Root>;
```

이처럼 함께 동작하는 UI를 여러 컴포넌트로 나누어 조합하는 방식을 **컴파운드 컴포넌트**(compound component) 패턴이라고 합니다. 사용하는 쪽에서 배치를 정하는 대신, 라이브러리 안에서는 라벨과 입력창, 오류 메시지 사이의 연결을 유지해야 합니다. 위 예제에서 `Field.Label`과 `Field.Control`은 형제 요소도 아니지만 같은 필드로 동작해야 합니다.

## `Field.Root` 아래에서 컴포넌트들이 정보를 공유합니다

사용 예제에서 `Field.Label`은 div 안에 있고 `Field.Error`는 입력창 뒤에 있습니다. 이 배치를 유지하면서 함께 동작하려면, DOM에서 가까운 요소를 찾는 대신 같은 필드에 속한다는 정보를 공유해야 합니다.

Base UI는 `Field.Root` 안에 두 Provider를 둡니다. `FieldRoot`는 `Field.Root`의 내부 구현 이름이며, 필드 상태를 관리하는 `FieldRootInner`를 `LabelableProvider` 안에서 렌더링합니다.

```tsx
export const FieldRoot = React.forwardRef(function FieldRoot(
  componentProps: FieldRoot.Props,
  forwardedRef: React.ForwardedRef<HTMLDivElement>,
) {
  return (
    <LabelableProvider>
      <FieldRootInner {...componentProps} ref={forwardedRef} />
    </LabelableProvider>
  );
});
```

`FieldRootInner`는 다시 `FieldRootContext.Provider`로 하위 요소를 감쌉니다. 전체 구조와 두 Context의 쓰임은 다음과 같습니다.

```text
Field.Root
└─ LabelableProvider — 라벨·입력창·설명 ID 공유
   └─ FieldRootInner
      └─ FieldRootContext.Provider — 필드 상태·검증 함수 공유
         ├─ Field.Label
         ├─ Field.Control
         └─ Field.Error
```

| 공유하는 정보            | 사용하는 컴포넌트                                                                         |
| ------------------------ | ----------------------------------------------------------------------------------------- |
| 라벨·입력창·설명 ID      | `Field.Label`과 `Field.Control`이 DOM 속성으로 연결하고, `Field.Error`가 메시지 ID를 등록 |
| 상태 변경·검증 함수      | `Field.Control`이 호출해 필드 상태와 검증 결과를 갱신                                     |
| 검증 결과 `validityData` | `Field.Error`가 읽어 메시지 표시 여부를 결정                                              |

하위 컴포넌트가 호출하는 `useFieldRootContext`는 내부에서 `React.useContext(FieldRootContext)`를 사용합니다. `Field.Root`가 자식을 직접 찾아 props를 넣어 주는 방식이 아니므로, `Field.Label`을 레이아웃용 div로 감싸도 같은 Context를 읽을 수 있습니다.

여기서 입력값과 필드 상태는 구분해야 합니다. 입력값은 닉네임 문자열이고, 필드 상태는 수정 여부나 검증 결과 같은 정보입니다. 입력값을 부모의 `value`로 관리해도 필드의 검증 결과는 `Field.Root`에서 공유할 수 있습니다. 입력값을 비제어 방식으로 관리할 때도 이 Context 연결은 그대로 사용합니다.

## `Field.Control`은 입력 이벤트와 부모의 value를 구분합니다

`Field.Control`은 `value !== undefined`로 제어 입력인지 판단하고, 실제 input에는 그 결과에 따라 `value` 또는 `defaultValue`를 전달합니다. 비제어 입력의 현재 값을 별도 state에 복사하는 대신 DOM에 맡기는 구현입니다.

비제어 입력은 입력 이벤트에서 읽은 DOM 값으로 검증할 수 있습니다. 제어 입력에서는 부모가 입력값을 바꾸거나 기존 값을 유지할 수 있으므로, 이벤트에서 읽은 값과 실제로 표시할 값이 다를 수 있습니다. 따라서 부모가 `value`에 반영한 값을 기준으로 검증해야 합니다.

`Field.Control`의 내부 구현인 `FieldControl`에서 정보를 읽고, 입력값을 처리하고, input을 만드는 순서로 보겠습니다. 각 코드의 변수와 함수는 같은 `FieldControl` 안에서 사용합니다. 원본은 글 끝의 ‘`Field.Control`의 값 처리’에서 확인할 수 있습니다.

### props와 Context에서 필요한 정보 받기

`Field.Control`이 받는 정보는 사용하는 화면이 결정할 값과, `Field.Root` 아래에서 함께 사용할 필드 상태로 나뉩니다.

```tsx
// 사용하는 화면이 넘긴 값·콜백과 나머지 input 속성을 분리합니다.
// value는 제어 값이고, defaultValue는 비제어 입력의 초기값입니다.
const {
  render,
  className,
  id: idProp,
  name: nameProp,
  value,
  disabled: disabledProp = false,
  onValueChange,
  defaultValue,
  autoFocus = false,
  style,
  ...elementProps
} = componentProps;

// Field.Root의 상태와 변경 함수를 받으므로 Field.Control에 같은 state를 따로 만들지 않습니다.
// 여기서 setDirty를 호출하면 Field.Root의 상태 변경 함수가 실행됩니다.
const {
  state: fieldState,
  name: fieldName,
  disabled: fieldDisabled,
  setTouched,
  setDirty,
  validityData,
  setFilled,
  validationMode,
  validation,
} = useFieldRootContext();
const { clearErrors } = useFormContext();

// Field.Root가 비활성화한 필드는 Field.Control에서 다시 활성화할 수 없습니다.
const disabled = fieldDisabled || disabledProp;
const name = fieldName ?? nameProp;
const state = { ...fieldState, disabled };

// Field.Label과 공유하는 ID를 input의 접근성 속성에 연결합니다.
const { labelId } = useLabelableContext();
const id = useLabelableId({ id: idProp });
// 변경 콜백의 유무가 아니라 value의 유무로 제어 여부를 판단합니다.
// 빈 문자열도 전달된 값이므로 제어 입력에 해당합니다.
const isControlled = value !== undefined;
// DOM 값은 문자열이므로 초기값과 비교할 제어 값도 문자열로 맞춥니다.
const serializedValue = value == null ? undefined : String(value);
```

| 정보                                     | 출처                                  | 역할                                                             |
| ---------------------------------------- | ------------------------------------- | ---------------------------------------------------------------- |
| `value`, `defaultValue`, `onValueChange` | `Field.Control`의 props               | 화면이 값의 관리 방식을 선택하고 변경을 받음                     |
| `validityData`, `setDirty`, `validation` | `Field.Root`의 Context                | 같은 필드의 상태를 읽고 검증을 요청                              |
| `labelId`, 컨트롤 ID                     | 라벨 관련 Context와 Hook              | 따로 렌더링한 라벨과 input을 연결                                |
| `name`, `disabled`                       | props와 `Field.Root`의 Context를 조합 | `Field.Root`의 이름을 우선 사용하고, 양쪽의 비활성화 설정을 반영 |

`setDirty`를 `Field.Control`에서 호출해도 바뀌는 것은 `Field.Root`의 상태입니다. 입력값을 전달할 props와 필드 상태를 공유할 Context가 여기서 같은 `Field.Control` 안에 모입니다. `onValueChange`만 전달하고 `value`를 전달하지 않았다면 비제어 입력으로 동작합니다.

### 비제어 입력은 이벤트에서, 제어 입력은 prop 변경 후 갱신하기

같은 입력 이벤트를 받아도 값을 확정하는 시점은 다릅니다. 먼저 input에 전달할 내부 props 객체의 `onChange` 메서드를 보겠습니다.

```tsx
onChange(event) {
  const inputValue = event.currentTarget.value;
  const details = createChangeEventDetails(
    REASONS.none,
    event.nativeEvent,
  );
  // 두 방식 모두 변경을 알리지만, 부모가 이 값을 그대로 반영할지는 별개입니다.
  onValueChange?.(inputValue, details);

  // 거부되거나 가공되기 전의 DOM 값이 필드 검증에 반영되지 않도록 멈춥니다.
  // 확정된 값은 useValueChanged의 콜백에서 처리합니다.
  if (isControlled) {
    return;
  }
  // 이 아래는 비제어 입력입니다. DOM 값으로 Field.Root의 상태를 갱신합니다.
  // 검증이 markedDirtyRef를 읽으므로 setDirty를 먼저 호출합니다.
  setDirty(inputValue !== (validityData.initialValue ?? ''));
  setFilled(inputValue !== '');
  // 네이티브 이벤트나 onValueChange의 details로 취소한 변경은 검증하지 않습니다.
  if (!event.nativeEvent.defaultPrevented && !details.isCanceled) {
    clearErrors(name);
    validation.change(inputValue);
  }
}
```

비제어 입력에서 ‘자몽’을 지우면 DOM의 현재 값은 빈 문자열입니다. 부모에게 변경을 알린 뒤 `Field.Root`의 dirty·filled를 갱신하고, 취소되지 않은 이벤트라면 같은 값으로 검증을 요청합니다.

검증 함수는 사용자가 한 번이라도 값을 수정했는지 확인해 필수값 오류의 표시를 판단합니다. 그래서 `setDirty`는 React state뿐 아니라 수정 이력을 담은 `markedDirtyRef`도 즉시 바꿉니다.

```tsx
// FieldRootInner 안: dirtyProp은 입력값 value와 별개인 필드 상태 prop입니다.
const [dirtyState, setDirtyUnwrapped] = React.useState(false);
const dirty = dirtyProp ?? dirtyState;
const markedDirtyRef = React.useRef(dirty);

const setDirty: typeof setDirtyUnwrapped = useStableCallback((value) => {
  // dirty를 외부에서 지정하면 내부 이벤트로 덮어쓰지 않습니다.
  if (dirtyProp !== undefined) {
    return;
  }
  if (value) {
    // 이 이벤트에서 이어질 검증이 수정 이력을 바로 읽을 수 있게 합니다.
    markedDirtyRef.current = true;
  }
  setDirtyUnwrapped(value);
});
```

`dirty`는 현재 값이 초기값과 다른지이고, `markedDirtyRef`는 수정한 적이 있는지를 기록합니다. 초기값으로 돌아와도 수정 이력은 남습니다. `setDirty`를 먼저 호출해야 같은 이벤트 안에서 실행되는 검증이 이 이력을 읽을 수 있습니다. 외부 `dirty` prop을 사용한다면 이 ref도 외부 값에 맞춰 별도 effect에서 갱신합니다.

제어 입력은 변경을 알린 뒤 반환합니다. 부모가 입력을 거부하거나 다른 문자열로 바꿀 수 있으므로, 이벤트에서 읽은 값을 그대로 검증하지 않습니다. 부모가 반영한 값은 같은 `Field.Control` 본문에 있는 `useValueChanged`에서 처리합니다.

```tsx
// 제어 입력의 onChange에서는 검증하지 않고 부모의 결정을 기다립니다.
// 부모가 반영한 문자열 값이 달라졌을 때만 이 콜백이 실행됩니다.
useValueChanged(serializedValue, () => {
  // 비제어 입력의 변경은 onChange에서 처리하므로 여기서는 반환합니다.
  if (serializedValue === undefined) {
    return;
  }
  clearErrors(name);
  setDirty(serializedValue !== (validityData.initialValue ?? ''));
  validation.change(serializedValue);
});
```

`useValueChanged`는 이전 값을 ref에 보관하고 effect에서 현재 값과 비교합니다. `serializedValue`가 달라졌을 때만 콜백을 호출하므로, 제어 입력의 상태와 검증은 부모가 반영한 값에 맞춰 갱신됩니다.

닉네임을 지우는 행동을 두 방식에서 따라가면 차이가 보입니다.

| 단계           | 비제어 입력                       | 제어 입력                                     |
| -------------- | --------------------------------- | --------------------------------------------- |
| 입력 이벤트    | DOM에서 빈 문자열을 읽음          | DOM에서 빈 문자열을 읽음                      |
| 변경 알림      | `onValueChange` 호출 후 계속 실행 | `onValueChange` 호출 후 반환                  |
| 사용할 값      | 현재 DOM 값                       | 부모가 반영한 `value`                         |
| 상태·검증 갱신 | `onChange`에서 실행               | 값이 달라지면 `useValueChanged` 콜백에서 실행 |

부모가 빈 닉네임을 허용하지 않아 기존 `value`를 유지하면 ‘자몽’이 남고, 값 변경에 따른 검증도 실행되지 않습니다. 반대로 추천 닉네임 버튼이 부모의 state를 바꾸면 입력 이벤트 없이도 새 값에 맞춰 상태를 갱신합니다. 이 두 경우를 모두 처리하려면 입력 이벤트와 값의 변경을 구분해야 합니다.

### DOM에 연결하고 현재 값 등록하기

`Field.Root`가 검증하거나 초기값을 보관하려면 어떤 입력창의 값을 읽어야 하는지 알아야 합니다. `Field.Control`은 DOM ref와 두 방식의 값을 읽는 방법을 함께 등록합니다.

```tsx
// 비제어 입력의 값은 필요할 때 실제 DOM에서 읽습니다.
const getValueFromInput = useStableCallback(
  () => validation.inputRef.current?.value,
);
// Field.Root가 검증하거나 초기값을 저장할 수 있도록 DOM ref와 값 읽는 방법을 등록합니다.
// 제어 값은 serializedValue로, 비제어 값은 getValueFromInput으로 제공합니다.
useRegisterFieldControl(
  validation.inputRef,
  id,
  serializedValue,
  getValueFromInput,
  !disabled,
  nameProp,
);

// 타이핑 외에도 초기 표시·부모의 값 변경에 filled를 맞춥니다.
// 제어 값이 있으면 그 값을 사용하고, 없으면 연결된 DOM 값을 읽습니다.
useIsoLayoutEffect(() => {
  const currentValue = serializedValue ?? validation.inputRef.current?.value;
  if (currentValue !== undefined) {
    setFilled(currentValue !== '');
  }
}, [serializedValue, defaultValue, validation.inputRef, setFilled]);
```

`useRegisterFieldControl`은 Context에서 받은 등록 함수를 호출합니다. `Field.Root` 쪽에서는 제어 값이 있으면 `serializedValue`를, 없으면 `getValueFromInput`으로 읽은 DOM 값을 사용할 수 있습니다. 처음 등록할 때 보관한 값은 이후 dirty 비교의 기준이 됩니다.

등록 코드와 함께 있는 effect는 입력창에 값이 있는지도 `Field.Root`의 `filled`에 맞춥니다. 입력 이벤트뿐 아니라 최초 표시와 부모의 값 변경도 반영해야 하므로, `onChange` 바깥에서 처리합니다. 이 DOM ref는 다음 렌더링 코드에서 실제 input에 연결합니다.

앞에서 읽은 props와 Context 정보는 `useRenderElement`에서 실제 input의 속성이 됩니다. 이미 본 `onChange`와 blur·Enter의 세부 처리는 위치만 남겼습니다.

```tsx
const inputRef = React.useRef<HTMLElement>(null);
const setFocused = useSetFieldFocused(disabled, inputRef);

return useRenderElement('input', componentProps, {
  // 외부 ref와 내부 포커스 관리용 ref가 같은 렌더링 요소를 가리키게 합니다.
  ref: [forwardedRef, inputRef],
  state,
  props: [
    {
      id,
      disabled,
      name,
      // Field.Root의 검증 함수가 현재 입력창의 DOM과 네이티브 validity를 읽습니다.
      ref: validation.inputRef,
      'aria-labelledby': labelId,
      autoFocus,
      // 제어 입력은 매 렌더링의 값을, 비제어 입력은 초기값을 input에 전달합니다.
      ...(isControlled ? { value } : { defaultValue }),
      // onChange: 앞 절에서 살펴본 핸들러
      onFocus() {
        setFocused(true);
      },
      // onBlur·onKeyDown 처리 생략
    },
    // 사용자가 전달한 속성과 이벤트를 내부 props에 병합합니다.
    elementProps,
    // 병합된 props에 현재 오류 여부와 설명 ID를 더합니다.
    // Field.Error가 등록한 메시지 ID도 이 단계에서 aria-describedby로 연결됩니다.
    (props) => validation.getValidationProps(disabled, props),
  ],
  stateAttributesMapping: fieldValidityMapping,
});
```

`props` 배열은 내부 입력 속성, 사용자가 전달한 `elementProps`, 검증 속성을 차례로 합칩니다. `value` 또는 `defaultValue`를 적용하면서도 라벨 ID, DOM ref, 오류 설명을 같은 input에 연결하는 부분입니다.

이벤트 핸들러는 나중에 전달한 쪽부터 실행하므로 사용자 핸들러가 먼저 호출됩니다. `event.preventBaseUIHandler()`로 내부 핸들러를 막을 수도 있습니다. 마지막 `getValidationProps`는 현재 오류 여부와 메시지 ID를 받아 `aria-invalid`와 `aria-describedby`를 적용합니다. 이 속성에 들어갈 검증 결과는 두 입력 방식이 함께 사용하는 `Field.Root`에서 관리합니다.

## 두 입력 방식이 같은 검증 결과를 사용하는 과정

### `Field.Root`의 상태를 바꾸는 검증 함수

`Field.Control`이 호출한 `validation.change`는 `Field.Root`의 내부 Hook인 `useFieldValidation`에서 만든 함수입니다. `FieldRootInner`는 검증 결과를 React state에 보관하고, 그 setter를 Hook에 전달합니다.

```tsx
// FieldRootInner 안: 검증 결과를 보관합니다.
const [validityData, setValidityData] = React.useState<FieldValidityData>({
  state: DEFAULT_VALIDITY_STATE,
  error: '',
  errors: [],
  value: null,
  initialValue: null,
});

const validation = useFieldValidation({
  setValidityData,
  validate,
  validityData,
  validationDebounceTime,
  invalid,
  markedDirtyRef,
  state,
  shouldValidateOnChange,
  validationMode,
  registeredFieldIdRef,
});
```

이 호출의 `state`는 dirty·touched·filled·focused·valid·disabled를 모은 객체입니다. `validate`와 `validationMode`는 검증 방법과 시점을 정하고, `registeredFieldIdRef`는 등록된 필드를 가리킵니다. Hook이 만든 `validation`과 현재 `validityData`를 `FieldRootContext`에 넣기 때문에, `Field.Control`은 검증을 요청하고 `Field.Error`는 그 결과를 받을 수 있습니다.

### change에서 commit으로 검증 요청 전달하기

`useFieldValidation` 안에는 변경 요청을 받는 `change`와 검증을 실행하는 `commit`이 정의되어 있습니다. `change`는 검증 시점과 디바운스 설정을 확인하고, `commit`은 전달받은 값에 대해 DOM의 네이티브 검증 상태와 사용자 지정 `validate`의 결과를 확인합니다. 두 함수는 Hook이 반환하는 `validation` 객체에 함께 들어 있습니다.

`Field.Control`이 호출한 `validation.change`는 같은 Hook 안의 `commit`으로 요청을 전달합니다. 다음 코드의 `commit(value)`가 그 호출입니다.

```tsx
const change = useStableCallback((value: unknown, cancelPending = false) => {
  timeout.clear();
  // 이전 비동기 검증 결과가 새 입력의 결과를 덮어쓰지 못하게 합니다.
  validationCommitIdRef.current += 1;
  if (cancelPending) {
    return;
  }

  const validateOnChange = shouldValidateOnChange();
  if (validateOnChange && value !== '' && validationDebounceTime) {
    timeout.start(validationDebounceTime, () => {
      commit(value);
    });
  } else {
    commit(value, !validateOnChange);
  }
});
```

닉네임 예제는 `validationMode="onChange"`입니다. 입력값이 빈 문자열이면 디바운스를 기다리지 않고 `commit`으로 전달합니다. 이때 제어 입력의 `serializedValue`와 비제어 입력의 `inputValue`는 같은 `value` 매개변수로 들어갑니다. 이 함수부터는 입력 방식을 구분하지 않습니다.

### 검증 결과를 저장하면 `Field.Error`도 새 값을 읽습니다

`commit`은 네이티브 검증 상태와 사용자 지정 `validate`의 결과를 확인한 뒤 `publish`를 호출합니다. `publish`는 검증한 값·오류·초기값을 `makeValidityData`로 구성하고, `Field.Root`에서 받은 `setValidityData`로 저장합니다.

```tsx
function publish(
  validityState: FieldValidityData['state'],
  errorMessages: string[],
  externalInvalid?: boolean,
) {
  const nextValidityData = makeValidityData(validityState, errorMessages);
  updateRegisteredFieldValidity(nextValidityData, externalInvalid);
  // FieldRootInner에서 전달한 React state setter입니다.
  setValidityData(nextValidityData);
}
```

`updateRegisteredFieldValidity`는 폼에 등록된 필드의 검증 정보를 갱신합니다. 이어서 `setValidityData`가 `Field.Root`의 상태를 바꾸면 Context를 읽는 `Field.Error`에도 새 결과가 전달됩니다. 입력 이벤트를 직접 받지 않는 `Field.Error`가 입력값의 변경에 반응할 수 있는 연결입니다.

```text
Field.Control
  비제어: DOM 값 ────────────┐
                            ├─ validation.change → commit → publish
  제어: 부모가 반영한 value ─┘                              │
                                                           ▼
                                            Field.Root의 validityData
                                                           │ Context
                                                           ▼
                                             Field.Error의 표시 판단
```

<details>
<summary>commit의 검증 처리 코드 자세히 보기</summary>

`commit`은 `useFieldValidation` 안에서 `useStableCallback`으로 만든 비동기 함수입니다. 입력값을 받아 네이티브 검증 상태를 읽고, 필요한 경우 `Field.Root`에 전달한 `validate`를 실행한 뒤 결과를 저장합니다.

아래 코드는 `validationMode="onChange"`에서 전체 검증을 실행하는 부분입니다. 함수 안의 보조 함수 선언과 `revalidate`가 참일 때 기존 오류만 다시 확인하는 분기는 생략했습니다. `refreshState`는 등록된 입력창의 네이티브 검증 상태를 읽고, `publish`는 본문에서 본 결과 저장 함수입니다.

```tsx
const commit = useStableCallback(async (value: unknown, revalidate = false) => {
  // 비동기 검증을 기다리는 동안 새 입력이 들어왔는지 구분할 번호입니다.
  validationCommitIdRef.current += 1;
  const validationCommitId = validationCommitIdRef.current;

  // publish, getState 등 보조 함수 선언 생략
  function resolveRepresentativeInput() {
    return registeredInputs.size > 0
      ? findRepresentativeInput(registeredInputs, elementRef.current)
      : inputRef.current;
  }
  let element = resolveRepresentativeInput();
  function refreshState() {
    element = resolveRepresentativeInput();
    return element?.willValidate ? getState(element) : makeState(false);
  }
  // revalidate가 참일 때 기존 오류를 재검사하는 분기 생략

  timeout.clear();
  // 이전 사용자 지정 오류가 새 네이티브 검증에 섞이지 않도록 지웁니다.
  clearCustomValidity();

  // required, pattern 등 실제 DOM의 제약 조건을 먼저 확인합니다.
  let nextState: FieldValidityData['state'] = refreshState();
  let validationErrors = getNativeErrors(element);

  const isValidatingOnChange = shouldValidateOnChange();
  if (validationErrors.length === 0 || isValidatingOnChange) {
    // validate는 현재 값뿐 아니라 다른 필드의 값도 확인할 수 있습니다.
    const formValues = Array.from(formRef.current.fields.values()).reduce(
      (acc, field) => {
        if (field.name) {
          acc[field.name] = field.getValue();
        }
        return acc;
      },
      {} as Form.Values,
    );
    const resultOrPromise = validate(value, formValues);
    let result: string | string[] | null | void;

    if (
      typeof resultOrPromise === 'object' &&
      resultOrPromise !== null &&
      'then' in resultOrPromise
    ) {
      // 응답을 기다리는 동안 네이티브 오류는 유지하고,
      // 아직 유효성을 확정할 수 없다면 valid를 null로 표시합니다.
      if (nextState.valid === false) {
        publish(nextState, validationErrors);
      } else if (
        validationMode === 'onSubmit' ||
        !validityData.state.customError
      ) {
        nextState.valid = null;
        publish(nextState, validationErrors);
      }
      result = await resultOrPromise;

      // 더 최근의 검증이 시작됐다면 이전 응답으로 결과를 덮어쓰지 않습니다.
      if (validationCommitId !== validationCommitIdRef.current) {
        return;
      }
      nextState = refreshState();
    } else {
      result = resultOrPromise;
    }

    // validate가 반환한 문자열·배열에서 비어 있지 않은 오류만 사용합니다.
    validationErrors = result
      ? ([] as string[]).concat(result).filter(Boolean)
      : [];
    if (validationErrors.length > 0) {
      nextState.valid = false;
      nextState.customError = true;
      if (element?.willValidate) {
        setCustomValidity(element, validationErrors.join('\n'));
      }
    } else {
      validationErrors = getNativeErrors(element);
    }
  }

  // 네이티브 검증과 사용자 지정 검증의 결과를 Field.Root에 저장합니다.
  publish(nextState, validationErrors);
});
```

닉네임을 지운 경우에는 먼저 `refreshState`가 필수값 누락 상태를 확인합니다. 예제에 별도의 `validate`를 지정하지 않아도 네이티브 검증 결과로 오류를 표시할 수 있습니다. 사용자 지정 검증 함수가 오류 메시지를 반환하면 `customError`도 설정하고, 마지막에 `publish`로 결과를 저장합니다.

비동기 검증에서도 부모가 관리하는 값인지 DOM에서 읽은 값인지보다, 지금 처리하는 응답이 최신 입력에 대한 것인지가 중요합니다. 검증 번호를 비교하는 코드는 이전 응답이 새 결과를 덮어쓰는 일을 막습니다.

`revalidate`는 입력값의 제어 여부와 다른 설정입니다. `onBlur`처럼 전체 검증을 다른 시점에 실행하는 모드에서, 입력 중에는 기존 오류가 해소됐는지 다시 확인하는 데 사용합니다.

`publish`가 호출하는 `makeValidityData`는 검증 결과와 오류를 하나의 객체로 만듭니다. `initialValue`를 유지하므로 검증할 때마다 dirty의 비교 기준이 바뀌지 않습니다.

```tsx
function makeValidityData(
  validityState: FieldValidityData['state'],
  errorMessages: string[],
): FieldValidityData {
  const errors = validityState.valid === false ? errorMessages : [];
  return {
    value,
    state: validityState,
    error: errors[0] ?? '',
    errors,
    // 검증할 때마다 초기값을 바꾸지 않아 dirty 비교 기준이 유지됩니다.
    initialValue: validityData.initialValue,
  };
}
```

</details>

## `Field.Error`가 결과를 읽고 입력창의 설명에 연결합니다

`Field.Error`의 내부 구현인 `FieldError`는 `FieldRootContext`에서 검증 결과를 읽습니다. 메시지 표시 여부와 ID 등록을 결정하는 코드를 보겠습니다. 렌더링과 전환 애니메이션 처리는 생략했습니다.

```tsx
// Field.Control이 요청한 검증 결과를 Field.Root의 같은 Context에서 읽습니다.
// Field.Error는 value를 직접 받거나 제어·비제어를 구분하지 않습니다.
const { validityData, state: fieldState, name } = useFieldRootContext(false);
const { setMessageIds } = useLabelableContext();
const { errors } = useFormContext();

// 폼에서 이 필드 이름으로 전달한 외부 오류도 표시 판단에 사용합니다.
const formError = name && Object.hasOwn(errors, name) ? errors[name] : null;
const hasFormError = !!(Array.isArray(formError)
  ? formError.length
  : formError);
const hasSpecificMatch = typeof match === 'string';
let rendered = false;
if (match === true) {
  // 표시를 직접 지정한 경우이므로 자동 검증 조건보다 우선합니다.
  rendered = true;
} else if (fieldState.disabled) {
  rendered = false;
} else if (hasSpecificMatch) {
  // 예: match="valueMissing"이면 필수값 누락 결과만 읽습니다.
  rendered = Boolean(validityData.state[match]);
} else {
  rendered = hasFormError || validityData.state.valid === false;
}

useIsoLayoutEffect(() => {
  if (!rendered || !id) {
    return undefined;
  }
  // 보이는 메시지를 input의 설명으로 연결하도록 공유 ID 목록에 등록합니다.
  setMessageIds((v) => v.concat(id));
  return () => {
    // 메시지가 숨겨지거나 unmount되면 오래된 설명 ID가 남지 않게 제거합니다.
    setMessageIds((v) => v.filter((item) => item !== id));
  };
}, [rendered, id, setMessageIds]);
```

예제의 `match="valueMissing"`은 검증 결과 중 필수값 누락 여부를 선택합니다. 문자열 `match`가 없으면 폼에서 전달한 오류나 전체 검증 결과로 표시 여부를 정합니다. `match={true}`이면 직접 표시하도록 지정할 수도 있습니다. 어느 조건에서도 제어·비제어 입력을 구분하지는 않습니다. `Field.Control`이 각 방식에 맞는 값을 같은 검증 함수에 전달했고, `Field.Error`는 `Field.Root`가 저장한 결과를 읽기 때문입니다.

메시지 ID를 관리하는 effect는 메시지가 표시될 때 ID를 등록하고, 표시가 끝나거나 컴포넌트가 제거되면 등록을 정리합니다. `LabelableProvider`가 이 ID들을 `aria-describedby`로 모으고, `Field.Control` 코드의 마지막 `validation.getValidationProps`가 이를 입력창에 적용합니다. 검증 상태에 따른 `aria-invalid`도 이 단계에서 더합니다. 그래서 오류가 생기면 화면에 메시지가 나타나는 동시에 어느 입력창에 대한 설명인지도 연결되고, 메시지가 사라지면 오래된 ID도 남지 않습니다.

## 배치와 값의 관리 방식을 각각 선택할 수 있는 이유

Base UI는 `Field.Control`에서 값이 확정되는 시점을 구분하고, 이후의 검증과 결과 표시는 `Field.Root`의 Context를 통해 공유합니다. 그래서 입력값을 부모가 관리하는지와 관계없이 같은 `Field.Label`과 `Field.Error`를 조합할 수 있습니다.

`Field.Root`의 dirty·touched를 외부에서 지정할 수 있는 기능은 입력값의 제어·비제어와 별개입니다. `Field.Control`의 `value`는 닉네임을 누가 관리할지 정하고, `Field.Root`의 상태 props는 수정 여부 등의 필드 상태를 외부에서 지정할지 정합니다. 이 둘을 구분해야 부모의 값, 입력창의 표시, 오류 메시지가 서로 어긋나지 않게 사용할 수 있습니다.

## 살펴본 소스

코드는 Base UI v1.9.0 기준입니다. 본문에서 따라간 순서대로 묶었습니다.

- [`Field.Root`와 검증](https://github.com/mui/base-ui/tree/v1.9.0/packages/react/src/field/root): `FieldRoot.tsx`의 Provider·Context 값 구성, `useFieldValidation.ts`의 `change`와 `publish`.
- [`Field.Control`의 값 처리](https://github.com/mui/base-ui/blob/v1.9.0/packages/react/src/field/control/FieldControl.tsx#L29-L187): props·Context 읽기, 컨트롤 등록, 제어 값 변경 감지, 이벤트와 렌더링 속성 구성.
- [`Field.Error`의 결과 사용](https://github.com/mui/base-ui/blob/v1.9.0/packages/react/src/field/error/FieldError.tsx#L33-L63): 검증 결과로 표시 여부를 정하고 메시지 ID를 등록하는 부분.
- [라벨과 설명 ID 공유](https://github.com/mui/base-ui/tree/v1.9.0/packages/react/src/internals/labelable-provider): `LabelableProvider.tsx`의 설명 ID 관리와 `useLabel.ts`의 라벨 속성 구성.

<!--
Base UI source excerpts, adapted for explanation.
MIT License

Copyright (c) 2019 Material-UI SAS

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
-->
