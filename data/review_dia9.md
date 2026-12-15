# Revisión manual Día 9 (k=6, traducción, 1.2, per_url=2, fetch=20)

## Caso 1: How do I respond to a click event in React?

Resultado: respondida | cita la página esperada: sí

To respond to a click event in React, you can declare an event handler function inside your component and then pass it as a prop to the appropriate JSX tag, such as `onClick={handleClick}` [1, 4]. Note that you should pass the function down without parentheses at the end so React calls it only when the user clicks [1]. Alternatively, you can define an event handler inline in the JSX or use an arrow function [4].

Fuentes:

- https://react.dev/learn
- https://react.dev/learn/responding-to-events

**Veredicto (correcta / incompleta / incorrecta):** correcta

## Caso 3: How do I show different UI depending on a condition?

Resultado: respondida | cita la página esperada: sí

In React, you can conditionally render JSX and show different UI depending on a condition by using JavaScript syntax such as `if` statements, `&&`, and `? :` operators [2, 3]. For example, components can use a series of `? :` conditions or `if` statements to display different information based on specific props [3].

Fuentes:

- https://react.dev/learn/describing-the-ui
- https://react.dev/learn/conditional-rendering

**Veredicto (correcta / incompleta / incorrecta):** correcta

## Caso 14: How do I write a story with args?

Resultado: respondida | cita la página esperada: sí

Args are Storybook's mechanism for defining a component's arguments in a single JavaScript object to dictate how it should render [2]. They represent concepts like React's props, Vue's props, or Angular's @Input [3]. You can use args to dynamically change props, slots, styles, and inputs without modifying your underlying component code [2]. Additionally, you can separate and compose args across multiple stories or composite components [1].

Fuentes:

- https://storybook.js.org/docs/writing-stories/args
- https://storybook.js.org/docs/writing-stories/args
- https://storybook.js.org/docs/writing-stories

**Veredicto (correcta / incompleta / incorrecta):** incompleta

## Caso 21: ¿Cómo mantengo el estado en un componente?

Resultado: respondida | cita la página esperada: no

Para agregar estado a un componente de clase, se debe asignar un objeto a una propiedad llamada state y, para actualizarlo, se debe llamar a this.setState [5]. Además, al escribir un componente, se debe considerar qué información debe ser no controlada mediante estado y cuál debe ser controlada mediante props [6].

Fuentes:

- https://react.dev/reference/react/Component
- https://react.dev/learn/sharing-state-between-components

**Veredicto (correcta / incompleta / incorrecta):** incompleta

## Caso 25: ¿Cómo agrego un decorator para envolver mis stories?

Resultado: respondida | cita la página esperada: sí

Puedes agregar un decorator para envolver tus stories y así añadir funcionalidad de renderizado extra, marcado o contexto de prueba [1, 3]. Los decorators se pueden configurar a nivel de story, de componente y de manera global [3].

Fuentes:

- https://storybook.js.org/docs/writing-stories/decorators
- https://storybook.js.org/docs/writing-stories

**Veredicto (correcta / incompleta / incorrecta):** correcta
